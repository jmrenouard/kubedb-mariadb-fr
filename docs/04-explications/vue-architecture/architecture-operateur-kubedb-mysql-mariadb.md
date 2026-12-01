# Architecture globale de l'opérateur KubeDB pour MySQL et MariaDB

KubeDB applique le modèle d'opérateur Kubernetes natif aux bases de données
à état. Il automatise le cycle de vie complet de MySQL et MariaDB sur tout
cluster Kubernetes compatible (`>= 1.26.0-0`).

Dans la version `v2026.11.15`, l'ensemble du plan de contrôle est distribué
dans un chart OCI unifié (`oci://ghcr.io/appscode-charts/kubedb`). Cette
architecture découple les responsabilités entre microservices spécialisés.

## Modèle d'opérateur cloud-native pour les charges à état

Les conteneurs applicatifs sans état s'adaptent naturellement au modèle
déclaratif de Kubernetes. Les bases de données exigent en revanche une
identité réseau stable, un stockage persistant et une orchestration fine.

KubeDB étend l'API Kubernetes avec des ressources personnalisées dédiées à
chaque moteur et à chaque opération. L'administrateur déclare l'état voulu,
puis les contrôleurs maintiennent la convergence en continu.

- **Provisionnement déclaratif :** traduction d'un objet `MySQL` ou
  `MariaDB` en `PetSet`, PVC, Services, Secrets et `AppBinding`.
- **Automatisation Day-2 :** exécution contrôlée des mises à jour, mises à
  l'échelle, rotations TLS et rotations d'identifiants.
- **Portabilité multi-environnements :** même API sur clouds publics,
  infrastructures sur site, OpenShift et clusters air-gapped.

## Architecture modulaire du plan de contrôle (v2026.11.15)

Le chart unifié `kubedb` `v2026.11.15` regroupe 16 sous-charts. Au lieu
d'un contrôleur monolithique, KubeDB sépare la validation, le déploiement,
les opérations Day-2, l'autoscaling et les extensions optionnelles.

```mermaid
flowchart TB
    API["kube-apiserver Kubernetes"]
    WH["Webhook Server :8443 (v0.45.0)"]
    CRD["CRD Manager (v0.24.0)"]
    CAT["Catalogues kubedb-catalog et kubestash (v2026.11.15)"]

    subgraph Core["Noyau actif par defaut"]
        PROV["Provisioner (v0.69.0)"]
        OPS["Ops-Manager (v0.56.0)"]
        AUTO["Autoscaler (v0.54.0)"]
        PET["PetSet (v2026.9.18) et Sidekick (v2026.6.22)"]
    end

    subgraph Opt["Modules optionnels activables"]
        SCH["Schema Manager (v0.45.0)"]
        COU["Courier (v0.9.0)"]
        SUP["Supervisor (v2026.2.16)"]
        GIT["GitOps (v0.17.0) et Metrics (v2026.11.15)"]
    end

    subgraph Data["Plan de donnees MySQL et MariaDB"]
        MY["Charges MySQL (v0.62.0) et MySQLDatabase"]
        MD["Charges MariaDB (v0.53.0), Galera et MaxScale"]
    end

    API -->|"Admission Mutating / Validating"| WH
    CRD -->|"Enregistrement CRD"| API
    CAT -->|"Versions et images"| PROV
    API --> PROV
    API --> OPS
    API --> AUTO
    PROV --> PET
    AUTO -->|"OpsRequest"| OPS
    OPS -->|"Recommendation"| SUP
    SUP -->|"OpsRequest approuve"| OPS
    PROV --> MY
    PROV --> MD
    OPS --> MY
    OPS --> MD
    SCH -->|"Multitenancy KubeVault"| MY
    COU -->|"Branch et Migration"| MY
    COU -->|"Branch et Migration"| MD
    GIT -->|"Reconciliation Git"| API
```

![Architecture modulaire du plan de contrôle (v2026.11.15) diagram 1](../../assets/diagrams/04-explications-vue-architecture-architecture-operateur-kubedb-mysql-mariadb-d1.png)

Ce découpage limite le rayon d'impact d'une défaillance et facilite la mise
à l'échelle indépendante de chaque boucle de réconciliation.

| Sous-chart | Version | État par défaut | Rôle architectural |
| :--- | :--- | :---: | :--- |
| `kubedb-crd-manager` | `v0.24.0` | Actif | Enregistre les CRD KubeDB et active optionnellement les CRD GitOps |
| `kubedb-webhook-server` | `v0.45.0` | Actif | Serveur d'extension API (`:8443`) pour webhooks de mutation et validation |
| `kubedb-provisioner` | `v0.69.0` | Actif | Crée et réconcilie les bases, `PetSet`, Services, Secrets et `AppBinding` |
| `kubedb-ops-manager` | `v0.56.0` | Actif | Exécute les `OpsRequest`, pilote `cert-manager` et émet les `Recommendation` |
| `kubedb-autoscaler` | `v0.54.0` | Actif | Calcule le dimensionnement CPU/mémoire (VPA) et stockage (`storage-metrics-server`) |
| `petset` | `v2026.9.18` | Actif | Contrôleur de pods à état avec placement multi-zones (`PlacementPolicy`) |
| `sidekick` | `v2026.6.22` | Actif | Exécute les sidecars légers auxiliaires (archivage continu et tâches d'appui) |
| `kubedb-catalog` | `v2026.11.15` | Actif | Publie les catalogues `MySQLVersion` et `MariaDBVersion` et leurs images |
| `kubedb-kubestash-catalog` | `v2026.11.15` | Actif | Publie les addons de sauvegarde et restauration KubeStash par moteur |
| `ace-user-roles` | `v2026.6.12` | Actif | Provisionne les `ClusterRole` standards (désactivable sous ArgoCD) |
| `kubedb-gitops` | `v0.17.0` | Conditionnel | Traduit les manifestes `gitops.kubedb.com/v1alpha1` en `OpsRequest` |
| `kubedb-schema-manager` | `v0.45.0` | Inactif | Gère les ressources `MySQLDatabase` multi-locataires avec KubeVault |
| `kubedb-courier` | `v0.9.0` | Inactif | Orchestre le branchement CSI (`Branch`) et la migration CDC (`Migration`) |
| `supervisor` | `v2026.2.16` | Inactif | Applique `ApprovalPolicy` et `MaintenanceWindow` sur les `Recommendation` |
| `kubedb-metrics` | `v2026.11.15` | Inactif | Active l'export des métriques et l'intégration Prometheus/Panopticon |
| `operator-shard-manager` | `v2026.6.22` | Inactif | Partitionne la charge des contrôleurs sur les clusters à grande échelle |

## Filtrage par moteur avec `global.featureGates`

KubeDB prend en charge plus de vingt moteurs de bases de données. Pour
éviter le déploiement inutile de contrôleurs et de catalogues superflus, le
chart contrôle chaque moteur via `global.featureGates.<Engine>`.

Par défaut, sept moteurs sont activés : `Elasticsearch`, `Kafka`, `MariaDB`,
`MongoDB`, `MySQL`, `Postgres` et `Redis`. Tous les autres moteurs restent
désactivés jusqu'à activation explicite.

Dans un parc centré sur MySQL et MariaDB, maintenir uniquement `MySQL: true`
et `MariaDB: true` apporte trois bénéfices directs :

- **Empreinte mémoire réduite :** les boucles de surveillance et caches
  d'informers ne chargent que les ressources MySQL et MariaDB.
- **Surface API maîtrisée :** les catalogues actifs se limitent aux
  versions `MySQLVersion` et `MariaDBVersion` réellement exploitées.
- **Miroir air-gapped compact :** la synchronisation d'images se restreint
  aux listes `operator`, `mysql` et `mariadb` sans tirer les autres moteurs.

Cette même carte `global.featureGates` fonctionne de manière identique avec
Helm 3, les `Application` ArgoCD, les `HelmRelease` FluxCD, le chart
`kubedb-certified` et la ressource `Kubedb` sur OpenShift OperatorHub.

## Serveur d'extension API, webhooks et observabilité interne

Le composant `kubedb-webhook-server` agit comme serveur d'extension API
Kubernetes (`Extension API Server`). Il héberge les webhooks
`MutatingAdmissionWebhook` et `ValidatingAdmissionWebhook` sur le port TLS
`8443`.

Ce point de passage garantit l'intégrité des manifestes avant toute
persistance dans `etcd`. Il applique les valeurs par défaut, bloque les
variables interdites et protège les champs immuables comme `spec.storage`.

Le serveur d'extension expose ses propres métriques Prometheus sur le chemin
`/metrics` du port TLS `8443` via le endpoint `api` du Service `kubedb` :

- **Métriques API Server (7) :** compteurs d'audit, latences par verbe et
  expiration des certificats clients.
- **Métriques Go et processus (31) :** goroutines, tas mémoire, temps CPU
  et descripteurs de fichiers ouverts.
- **Métriques HTTP (4) :** volume, latence et taille des requêtes traitées
  par les webhooks.

Prometheus collecte ces métriques soit via le mode intégré
(`prometheus.io/builtin`), soit via Prometheus Operator
(`prometheus.io/operator`) à travers un objet `ServiceMonitor`.

## Modèle réseau interne et isolation zéro confiance

KubeDB fonctionne sans aucun accès Internet dès que les images requises
résident dans un registre privé accessible par le cluster. Sur le plan
interne, la génération optionnelle de politiques réseau
(`global.networkPolicy.enabled: true`) applique le moindre privilège.

Le paramètre `global.networkPolicy.flavor` adapte l'API réseau à la couche
CNI du cluster :

- **`kubernetes` (défaut) :** génère des ressources standard
  `networking.k8s.io/v1` `NetworkPolicy`, portables sur tout CNI compatible.
- **`cilium` :** génère des ressources `CiliumNetworkPolicy` pour tirer
  parti du filtrage eBPF natif sur les clusters exécutant Cilium.

Quelle que soit la variante retenue ou une gestion manuelle externe, cinq
flux internes restent strictement indispensables au plan de contrôle :

1. Opérateur KubeDB vers `kube-apiserver` pour la réconciliation et le
   statut des ressources.
2. Opérateur KubeDB vers les pods de bases de données pour les contrôles de
   santé.
3. Pods de bases de données vers `kube-apiserver` pour le basculement
   (mise à jour du label de rôle primaire par le pod élu).
4. Jobs et pods de sauvegarde vers les pods de bases de données, les
   volumes sur le nœud et le stockage objet (S3 ou MinIO).
5. Pods de bases de données vers le service DNS du cluster.

Sur les clusters GKE privés, une règle de pare-feu ouvre le port TCP `8443`
des nœuds. Le plan de contrôle managé joint ainsi les webhooks d'admission.

## Sections associées

| Thème | Document |
| :--- | :--- |
| Cycle de vie MariaDB | [Cycle de vie et architecture de sécurité MariaDB](cycle-de-vie-kubedb-mariadb.md) |
| Parité MySQL et MariaDB | [Cycle de vie de l'opérateur MySQL et parité avec MariaDB](cycle-de-vie-operateur-mysql-et-parite-mariadb.md) |
| Matrice des 16 sous-charts | [Matrice de compatibilité et sous-charts (v2026.11.15)](../../03-reference/architecture-specs/matrice-compatibilite-et-sous-charts-operateur.md) |
| Métriques `:8443` et flux | [Métriques de l'opérateur et flux réseau obligatoires](../../03-reference/configuration/metriques-et-securite-reseau-operateur.md) |
| Décision chart et licence | [ADR-004 : Chart unifié, Feature Gates et licence](../decisions-architecture/adr-004-chart-unifie-et-modele-licence-operateur.md) |
| Installation opérateur | [Installer l'opérateur KubeDB avec Helm 3 ou YAML](../../02-guides-pratiques/deploiement/installer-operateur-kubedb-helm.md) |
