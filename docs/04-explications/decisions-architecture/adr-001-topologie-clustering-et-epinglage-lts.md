# ADR-001 : choix de topologie de clustering et épinglage LTS pour MaxScale

| Attribut | Valeur |
| :--- | :--- |
| **Statut** | Accepté |
| **Date** | `2026-11-15` |
| **Décideurs** | Ingénierie Base de Données, Ingénierie Plateforme |
| **Version cible** | KubeDB MariaDB `v2026.11.15` |

## Contexte

KubeDB `v2026.11.15` enrichit le catalogue jusqu'à MariaDB `12.3.2` (15
versions disponibles). Parallèlement, la plateforme offre quatre topologies
distinctes : autonome, Galera mono-cluster, réplication avec MaxScale et
Galera distribué multi-cluster.

Les équipes ont besoin d'une matrice de décision claire pour choisir la
topologie et la version MariaDB adaptées à chaque charge. Un mauvais choix
expose soit à des conflits de réplication, soit à des incompatibilités
proxy lors des opérations Day-2.

Dans cette version `v2026.11.15`, les cinq guides `MariaDBReplication`
avec MaxScale (déploiement, basculement, mise à l'échelle horizontale,
verticale et extension de volume) épinglent explicitement `spec.version` à
`"11.8.5"` LTS.

## Vue d'architecture

```mermaid
flowchart TD
    Start["Besoin applicatif MariaDB"]
    HA{"Haute disponibilite requise ?"}
    MultiCluster{"Tolerance de panne inter-cluster ?"}
    RWPattern{"Charge dominee par lectures et routage proxy ?"}

    Standalone["Mode Autonome (MariaDB 12.3.2)"]
    Dist["Galera distribue OCM et KubeSlice (MariaDB 12.3.2)"]
    MaxScale["MariaDBReplication + MaxScale (MariaDB 11.8.5 LTS)"]
    Galera["Cluster Galera 3 noeuds (MariaDB 12.3.2)"]

    Start --> HA
    HA -->|"Non (dev et bac a sable)"| Standalone
    HA -->|"Oui"| MultiCluster
    MultiCluster -->|"Oui"| Dist
    MultiCluster -->|"Non (cluster unique)"| RWPattern
    RWPattern -->|"Oui (split R/W et bascule GTID)"| MaxScale
    RWPattern -->|"Non (ecritures multi-primaires)"| Galera
```

![Vue d'architecture diagram 1](../../assets/diagrams/04-explications-decisions-architecture-adr-001-topologie-clustering-et-epinglage-lts-d1.png)

## Options envisagées et compromis

| Option | Version par défaut | Cohérence et réplication | Basculement et routage | Complexité d'exploitation | Verdict |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **Autonome** | `12.3.2` | Instance unique, sans réplication | Redémarrage pod uniquement | Faible | **Retenue** (hors production) |
| **Galera mono-cluster** | `12.3.2` | Virtuellement synchrone `wsrep`, actif-actif | Aucun basculement primaire requis | Moyenne (quorum 3 nœuds) | **Retenue** (standard HA) |
| **MariaDBReplication + MaxScale** | `11.8.5` LTS | Asynchrone binlog/GTID, un primaire | Bascule auto `ReplicationMonitor` et `RW-Split-Router` | Moyenne (2 `PetSet` + proxy) | **Retenue** (charges lecture + LTS) |
| **Galera distribué (OCM)** | `12.3.2` | Virtuellement synchrone inter-cluster | Tolérance à la perte d'un cluster entier | Élevée (OCM + KubeSlice + DNS) | **Retenue** (DR multi-cluster) |

## Décision

Adopter MariaDB `12.3.2` comme version standard pour les instances
autonomes, les clusters Galera mono-cluster, les clusters Galera distribués
OCM et le branchement Courier.

Épingler systématiquement `spec.version: "11.8.5"` LTS sur tous les
déploiements `topology.mode: MariaDBReplication` associés à MaxScale.

Sélectionner Galera `12.3.2` par défaut pour la haute disponibilité sans
perte de transactions. Réserver `MariaDBReplication` avec MaxScale aux
charges à forte lecture exigeant le split lecture/écriture et un proxy SQL.

## Conséquences

### Positives

- Les clusters Galera bénéficient des dernières fonctionnalités MariaDB
  `12.3.2` et du branchement natif KubeDB Courier sur Ceph RBD.
- Les clusters `MariaDBReplication` conservent un cycle LTS éprouvé
  (`11.8.5`) pour la réplication GTID, MaxScale `RW-Split-Router` et les
  opérations Day-2 (`HorizontalScaling`, `VerticalScaling`,
  `VolumeExpansion`).
- Le cadre de choix évite la surcharge OCM/KubeSlice sur les charges qui
  n'exigent pas une continuité inter-cluster.

### Négatives et risques d'exploitation

- Deux lignées MariaDB (`12.3.2` et `11.8.5` LTS) coexistent dans le parc
  et exigent une veille distincte sur les correctifs de sécurité.
- En mode `MariaDBReplication`, toute écriture avec le compte `root` sur un
  réplica brise la séquence binlog. Les applications utilisent un compte
  non-root dédié.
- Le déploiement Galera distribué impose des prérequis stricts sur chaque
  spoke (`RawFeedbackJsonString`, passerelles WireGuard et redirection
  CoreDNS `*.slice.local`).

## Sections associées

| Thème | Document |
| :--- | :--- |
| Catalogue et matrice CRD | [Matrice des CRD et catalogue MariaDBVersion](../../03-reference/architecture-specs/matrice-crd-et-catalogue-versions.md) |
| Déploiement Galera `12.3.2` | [Déployer un cluster MariaDB Galera](../../02-guides-pratiques/deploiement/deployer-cluster-galera.md) |
| Déploiement MaxScale `11.8.5` LTS | [Déployer un cluster de réplication avec MaxScale](../../02-guides-pratiques/deploiement/deployer-replication-avec-maxscale.md) |
| Déploiement multi-cluster OCM | [Déployer un cluster Galera distribué](../../02-guides-pratiques/deploiement/deployer-cluster-galera-distribue.md) |
| Vue d'architecture | [Topologies de clustering et multi-cluster](../vue-architecture/topologies-clustering-et-distribue.md) |
