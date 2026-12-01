# Documentation KubeDB : Opérateur, MySQL et MariaDB (v2026.11.15)

KubeDB automatise le déploiement et l'exploitation de bases de données sur
Kubernetes (`>= 1.26.0-0`). Cette documentation couvre l'opérateur KubeDB
`v2026.11.15`, le moteur **MySQL** (`v0.62.0`, jusqu'à `9.7.1`) et le
moteur **MariaDB** (`v0.53.0`, jusqu'à `12.3.2` et `11.8.5` LTS).

## Nouveautés et portée de la version v2026.11.15

- **Chart OCI unifié et Feature Gates :** `oci://ghcr.io/appscode-charts/kubedb`
  regroupe 16 sous-charts filtrables par `global.featureGates.MySQL` et
  `global.featureGates.MariaDB` avec Helm 3, YAML, ArgoCD, FluxCD ou OpenShift.
- **Opérateur MySQL (`v0.62.0`) :** 15 versions jusqu'à `9.7.1`, Group
  Replication, InnoDB Cluster, `MySQLDatabase` multi-locataire avec
  KubeVault et plugin CLI `kubectl dba` (`v0.69.0`).
- **Catalogue MariaDB `12.3.2` et `11.8.5` LTS :** 15 versions jusqu'à
  `12.3.2` (`ghcr.io/appscode-images/mariadb:12.3.2-noble`), avec MaxScale
  épinglé sur `11.8.5` LTS pour la stabilité du basculement.
- **KubeDB Courier (`v0.9.0`) :** branchement Copy-on-Write sur Ceph RBD
  (local et OCM multi-cluster) avec rafraîchissement planifié, rotation
  root, post-actions PII et migration CDC (`MySQLMigration` et
  `MariaDBMigration`).
- **KubeDB Supervisor (`v2026.2.16`) :** gouvernance des recommandations de
  maintenance (`Recommendation`, `ApprovalPolicy`, `MaintenanceWindow`,
  `ClusterMaintenanceWindow`) pour versions, TLS et authentification.
- **Sécurité et observabilité opérateur :** politiques réseau
  `global.networkPolicy` (`kubernetes` ou `cilium`), métriques `:8443/metrics`,
  `storage-metrics-server`, `kube-prometheus-stack`, Panopticon `v2026.4.30`
  et Grafana Operator `v2026.6.12`.

## Fonctionnalités prises en charge (Opérateur, MySQL et MariaDB)

| Fonctionnalité | Statut | Portée technique v2026.11.15 |
| :--- | :---: | :--- |
| Installation opérateur et licences | ✓ | Helm 3, YAML, air-gapped, ArgoCD, FluxCD, OpenShift et `license-proxyserver` |
| Clustering MySQL et haute disponibilité | ✓ | Group Replication, InnoDB Cluster, Semi-Sync, Read Replicas (jusqu'à `9.7.1`) |
| Multitenancy MySQL déclaratif | ✓ | `MySQLDatabase` (`schema.kubedb.com/v1alpha1`) + `kubedb-schema-manager` + KubeVault |
| Clustering MariaDB et haute disponibilité | ✓ | Galera `12.3.2`, MaxScale `11.8.5` LTS, Galera distribué OCM |
| Volumes persistants durables | ✓ | `Durable` (PVC via `StorageClass`) et `Ephemeral` (`emptyDir`) |
| Sauvegarde instantanée et planifiée | ✓ | KubeStash (`BackupConfiguration`) et Stash logique |
| Archivage continu et reprise PITR | ✓ | `MariaDBArchiver`, `ArchiverRestore` (binlogs + snapshots CSI) vers S3 ou NFS |
| Branchement et migration CDC | ✓ | `courier.kubedb.com/v1alpha1` `Branch`, `MySQLMigration` et `MariaDBMigration` |
| Opérations Day-2 et recommandations | ✓ | `MySQLOpsRequest`, `MariaDBOpsRequest`, autoscaling, GitOps et Supervisor |
| Sécurité réseau, TLS et RBAC | ✓ | `global.networkPolicy` (`kubernetes`/`cilium`), `cert-manager`, `RotateAuth` et RBAC |
| Supervision Prometheus et Grafana | ✓ | Métriques opérateur `:8443`, Prometheus intégré/Operator, Panopticon et 4 tableaux |

## Cycle de vie d'un objet MariaDB

L'opérateur KubeDB surveille les ressources `MariaDB` (et `MySQL`) et
réconcilie les objets Kubernetes associés en continu.

![Cycle de vie MariaDB KubeDB](assets/architecture/mariadb-lifecycle.png)

## Carte de l'écosystème KubeDB MariaDB

```mermaid
flowchart TB
    CRD["Ressource MariaDB (kubedb.com/v1)"]
    Galera["Cluster Galera (MariaDB 12.3.2)"]
    MaxScale["Réplication MaxScale (MariaDB 11.8.5 LTS)"]
    Dist["Galera distribué (OCM et KubeSlice)"]
    Ops["Opérations Day-2 (MariaDBOpsRequest)"]
    Auto["Autoscaler et storage-metrics-server"]
    Prot["Protection (KubeStash et MariaDBArchiver PITR)"]
    Obs["Observabilité (Prometheus, Panopticon et Grafana)"]
    Branch["Branchement Courier (Branch sur Ceph RBD)"]

    CRD --> Galera
    CRD --> MaxScale
    CRD --> Dist
    Ops --> CRD
    Auto --> Ops
    Prot --> CRD
    CRD --> Obs
    CRD --> Branch
```

![Carte de l'écosystème KubeDB MariaDB diagram 1](assets/diagrams/index-d1.png)

## Accès directs Opérateur, MySQL et MariaDB

| Parcours rapide | Point d'entrée |
| :--- | :--- |
| Installer l'opérateur en bac à sable | [Tutoriel 0 : Installer l'opérateur KubeDB](01-tutoriels/00-installer-operateur-kubedb-bac-a-sable.md) |
| Déployer MySQL `9.7.1` en bac à sable | [Tutoriel 6 : Démarrage rapide MySQL 9.7.1](01-tutoriels/06-demarrage-rapide-mysql-autonome.md) |
| Installer l'opérateur en production | [Installer l'opérateur KubeDB (Helm 3 ou YAML)](02-guides-pratiques/deploiement/installer-operateur-kubedb-helm.md) |
| Déployer en air-gapped ou GitOps | [Air-Gapped](02-guides-pratiques/deploiement/installer-operateur-kubedb-air-gapped.md) et [ArgoCD, FluxCD, OpenShift](02-guides-pratiques/deploiement/installer-operateur-kubedb-gitops-openshift.md) |
| Comprendre l'architecture opérateur | [Architecture globale MySQL et MariaDB](04-explications/vue-architecture/architecture-operateur-kubedb-mysql-mariadb.md) |
| Consulter la matrice des sous-charts | [Compatibilité et sous-charts v2026.11.15](03-reference/architecture-specs/matrice-compatibilite-et-sous-charts-operateur.md) |

## Explorer la documentation

Chaque section répond à un besoin précis, de la prise en main guidée
jusqu'aux décisions d'architecture.

| Section | Objectif | Point d'entrée |
| :--- | :--- | :--- |
| **Tutoriels** | Apprendre par la pratique sur bac à sable local (7 ateliers) | [Tutoriels](01-tutoriels/index.md) |
| **Guides pratiques** | Exécuter des procédures d'exploitation et runbooks (35 guides) | [Guides pratiques](02-guides-pratiques/index.md) |
| **Référence** | Consulter les CRD, valeurs Helm, ports, CLI et statuts (16 fiches) | [Référence](03-reference/index.md) |
| **Explications** | Comprendre l'architecture, les compromis et les ADR (13 analyses) | [Explications](04-explications/index.md) |
