# Topologies de clustering, basculement et déploiement multi-cluster

KubeDB prend en charge trois architectures haute disponibilité pour
MariaDB : Galera multi-primaire, réplication standard avec MaxScale et
Galera distribué multi-cluster. Chaque topologie répond à des exigences
distinctes de cohérence et de routage.

## Réplication Galera multi-primaire

Un cluster MariaDB Galera fonctionne en mode actif-actif virtuellement
synchrone sur MariaDB `12.3.2`. L'interface `wsrep` diffuse les ensembles
d'écritures (*write-sets*) à tous les pairs au moment du commit.

![Topologie Galera MariaDB](../../assets/architecture/galera-small.png)

Chaque nœud accepte simultanément les lectures et les écritures sans point
de défaillance unique. La réplication parallèle au niveau ligne maintient
la cohérence entre les réplicas.

- **Contrôle d'appartenance automatique :** un nœud défaillant quitte le
  cluster et rejoint automatiquement la topologie après rétablissement.
- **Absence de bascule classique :** tous les pods possédant le même rôle,
  aucune promotion de primaire n'intervient lors d'une panne isolée.
- **Quorum impair recommandé :** un cluster de trois nœuds tolère une panne
  tout en préservant le composant primaire contre le *split-brain*.

## Réplication standard MariaDB avec MaxScale

Le mode `MariaDBReplication` associe un nœud primaire en lecture-écriture
et plusieurs réplicas asynchrones en lecture seule. En `v2026.11.15`, cette
topologie épingle MariaDB sur `11.8.5` LTS.

![Réplication](../../assets/architecture/mariadb-standard-replication.png)

KubeDB déploie deux `PetSet` distincts : les nœuds MariaDB (avec le
conteneur `md-coordinator`) et les proxys MaxScale (`<nom>-mx`). Trois
Services orientent le trafic applicatif et administratif.

- **`<nom>` :** expose le nœud primaire sur le port `3306`.
- **`<nom>-standby` :** expose les réplicas en lecture seule sur `3306`.
- **`<nom>-mx` :** expose le routeur MaxScale sur `3306` et son interface
  REST/GUI sur `8989` lorsque `enableUI: true` est actif.

Les réplicas démarrent en lecture seule pour préserver la séquence GTID.
Une écriture directe avec le compte `root` (privilèges `SUPER`) brise le
journal binaire, donc les applications emploient un compte dédié.

## Comparaison Galera et basculement MaxScale

Dans `MariaDBReplication`, le plugin `ReplicationMonitor` de MaxScale
surveille chaque serveur par requêtes de santé et suivi GTID. Le routeur
`RW-Split-Router` dirige les écritures vers le primaire et répartit les
lectures sur les réplicas.

```mermaid
flowchart TB
    subgraph Galera["Galera Multi-Primaire (MariaDB 12.3.2)"]
        GApp["Clients SQL"] --> GSvc["Service MariaDB (3306)"]
        GSvc --> G0["Pod 0 (RW)"]
        GSvc --> G1["Pod 1 (RW)"]
        GSvc --> G2["Pod 2 (RW)"]
        G0 <-->|"wsrep synchrone"| G1
        G1 <-->|"wsrep synchrone"| G2
        G0 <-->|"wsrep synchrone"| G2
    end

    subgraph MaxScale["MariaDBReplication + MaxScale (11.8.5 LTS)"]
        MApp["Clients SQL"] --> MX["Proxy MaxScale (RW-Split-Router)"]
        Mon["ReplicationMonitor"] -.->|"Sondes GTID et bascule"| M0
        Mon -.->|"Sondes GTID et bascule"| M1
        MX -->|"Ecritures"| M0["Pod 0 (Master)"]
        MX -->|"Lectures"| M1["Pod 1 (Slave)"]
        MX -->|"Lectures"| M2["Pod 2 (Slave)"]
        M0 -->|"Binlog asynchrone"| M1
        M0 -->|"Binlog asynchrone"| M2
    end
```

![Comparaison Galera et basculement MaxScale diagram 1](../../assets/diagrams/04-explications-vue-architecture-topologies-clustering-et-distribue-d1.png)

En cas de perte du nœud étiqueté `kubedb.com/role=Master`, MaxScale exécute
une séquence de basculement automatique en quelques secondes :

1. **Détection :** `ReplicationMonitor` identifie la perte du primaire.
2. **Sélection :** MaxScale choisit le réplica le plus avancé en GTID.
3. **Promotion :** MaxScale promeut le réplica élu en nouveau primaire.
4. **Reconfiguration :** les autres réplicas basculent sur ce primaire.
5. **Routage :** `RW-Split-Router` redirige les écritures et l'ancien
   primaire revient ensuite avec le rôle `Slave`.

## Topologie Galera distribuée multi-cluster

Pour survivre à la perte complète d'un cluster Kubernetes, KubeDB déploie
un cluster Galera `12.3.2` distribué (`spec.distributed: true`). Cette
architecture combine **Open Cluster Management (OCM)** et **KubeSlice**.

L'opérateur KubeDB tourne uniquement sur le cluster **Hub**
(`petset.features.ocm.enabled=true`). Chaque cluster **Spoke** exécute un
agent `klusterlet` et ne nécessite aucune installation locale de KubeDB.

```mermaid
flowchart TB
    subgraph Hub["Cluster Hub (demo-controller)"]
        KDB["Operateur KubeDB (OCM actif)"]
        PP["PlacementPolicy (indices 0, 2 et 1)"]
        MW["OCM ManifestWork et RawFeedbackJsonString"]
        KSC["KubeSlice Controller"]
        KDB --> PP
        KDB --> MW
    end

    subgraph Spoke1["Cluster Spoke 1 (demo-controller)"]
        P0["mariadb-0 et mariadb-2"]
        GW1["vl3-slice-router (WireGuard)"]
        DNS1["CoreDNS (*.slice.local)"]
    end

    subgraph Spoke2["Cluster Spoke 2 (demo-worker)"]
        P1["mariadb-1"]
        GW2["vl3-slice-router (WireGuard)"]
        DNS2["CoreDNS (*.slice.local)"]
    end

    MW -->|"Synchronisation pods"| Spoke1
    MW -->|"Synchronisation pods"| Spoke2
    KSC -.->|"SliceConfig"| GW1
    KSC -.->|"SliceConfig"| GW2
    GW1 <-->|"Tunnel VPN chiffre (wsrep)"| GW2
    P0 --- GW1
    P1 --- GW2
```

![Topologie Galera distribuée multi-cluster diagram 2](../../assets/diagrams/04-explications-vue-architecture-topologies-clustering-et-distribue-d2.png)

Trois briques techniques garantissent le fonctionnement du cluster étendu :

- **Retour d'état OCM :** l'option `RawFeedbackJsonString` sur chaque
  `Klusterlet` remonte l'état réel des pods distants vers le Hub. Sans ce
  paramètre, la ressource `MariaDB` reste bloquée hors état `Ready`.
- **Tunnel réseau KubeSlice :** un `SliceConfig` crée un réseau overlay
  WireGuard chiffré (`vl3-slice-router`) entre les passerelles étiquetées
  `kubeslice.io/node-type=gateway` sur chaque cluster.
- **Résolution DNS inter-cluster :** CoreDNS relaie la zone `*.slice.local`
  vers `kubeslice-dns` sur chaque cluster. Les nœuds Galera se découvrent
  par ces noms DNS avant même la formation du quorum.

La ressource `PlacementPolicy` répartit précisément les indices de réplicas
(par exemple `0` et `2` sur le contrôleur, `1` sur le worker) et fixe la
`storageClassName` propre à chaque cluster.

## Sections associées

| Thème | Document |
| :--- | :--- |
| Guide Galera | [Déployer un cluster MariaDB Galera](../../02-guides-pratiques/deploiement/deployer-cluster-galera.md) |
| Guide MaxScale | [Déployer un cluster de réplication avec MaxScale](../../02-guides-pratiques/deploiement/deployer-replication-avec-maxscale.md) |
| Guide multi-cluster | [Déployer un cluster Galera distribué](../../02-guides-pratiques/deploiement/deployer-cluster-galera-distribue.md) |
| Runbook d'astreinte | [Gérer le basculement et la reprise après sinistre](../../02-guides-pratiques/gestion-incidents/gerer-basculement-et-reprise-sinistre.md) |
| Ports et politiques | [Référence des ports réseau et politiques](../../03-reference/architecture-specs/ports-flux-et-politiques-suppression.md) |
| Arbitrage de topologie | [ADR-001 : Topologie et épinglage LTS](../decisions-architecture/adr-001-topologie-clustering-et-epinglage-lts.md) |
