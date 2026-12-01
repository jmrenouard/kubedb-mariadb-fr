# Matrice des CRD et catalogue MariaDBVersion (v2026.11.15)

Catalogue complet des ressources personnalisées Kubernetes, des 15 versions
`MariaDBVersion` et des topologies prises en charge par KubeDB MariaDB
`v2026.11.15`.

## 1. Matrice des CRD KubeDB MariaDB

| Ressource (`kind`) | Groupe API et version | Portée | Rôle technique |
| :--- | :--- | :--- | :--- |
| `MariaDB` | `kubedb.com/v1` (`v1alpha2` hérité) | Espace de noms | Déclare une instance autonome, Galera ou réplication MaxScale. |
| `MariaDBVersion` | `catalog.kubedb.com/v1alpha1` | Cluster | Associe un nom de version aux images conteneur, tâches et contraintes. |
| `MariaDBOpsRequest` | `ops.kubedb.com/v1alpha1` | Espace de noms | Pilote les opérations Jour-2 (mise à jour, mise à l'échelle, reconfiguration, TLS, auth). |
| `MariaDBAutoscaler` | `autoscaling.kubedb.com/v1alpha1` | Espace de noms | Configure l'autoscaling calcul et stockage de MariaDB. |
| `MariaDBArchiver` | `archiver.kubedb.com/v1alpha1` | Espace de noms | Gère l'archivage continu des binlogs et les sauvegardes PITR. |
| `Branch` | `courier.kubedb.com/v1alpha1` | Espace de noms | Crée, rafraîchit et nettoie des clones copy-on-write sur Ceph RBD. |
| `BranchWork` | `courier.kubedb.com/v1alpha1` | Espace de noms (hub OCM) | Suit la distribution multi-cluster d'une branche via OCM. |
| `MariaDBMigration` | `courier.kubedb.com/v1alpha1` | Espace de noms | Exécute les migrations schéma, instantané et CDC vers KubeDB. |
| `Recommendation` | `supervisor.appscode.com/v1alpha1` | Espace de noms | Émet des propositions approuvables (version, TLS, secret d'authentification). |
| `AppBinding` | `appcatalog.appscode.com/v1alpha1` | Espace de noms | Expose le point d'accès, le CA TLS et le secret de connexion d'une cible. |
| `BackupStorage` | `storage.kubestash.com/v1alpha1` | Espace de noms | Déclare un backend S3, GCS, Azure, NFS ou local pour KubeStash. |
| `RetentionPolicy` | `storage.kubestash.com/v1alpha1` | Espace de noms | Définit la durée et le nombre d'instantanés conservés. |
| `BackupConfiguration` | `core.kubestash.com/v1alpha1` | Espace de noms | Planifie les sessions de sauvegarde KubeStash. |
| `RestoreSession` | `core.kubestash.com/v1alpha1` | Espace de noms | Exécute une restauration KubeStash depuis un dépôt. |
| `GrafanaDashboard` | `openviz.dev/v1alpha1` | Espace de noms | Déclare un tableau de bord synchronisé par `grafana-operator`. |

## 2. Catalogue complet MariaDBVersion (15 entrées)

La version par défaut de la documentation `v2026.11.15` est `12.3.2`. Les
déploiements `MariaDBReplication` avec MaxScale utilisent la version LTS
`11.8.5`.

| Nom CRD | Version | Image conteneur (`spec.db.image`) | Base OS | Statut catalogue |
| :--- | :--- | :--- | :--- | :--- |
| `10.4.32` | `10.4.32` | `ghcr.io/appscode-images/mariadb:10.4.32-focal` | Ubuntu Focal | Pris en charge |
| `10.5.23` | `10.5.23` | `ghcr.io/appscode-images/mariadb:10.5.23-focal` | Ubuntu Focal | Pris en charge |
| `10.6.16` | `10.6.16` | `ghcr.io/appscode-images/mariadb:10.6.16-focal` | Ubuntu Focal | Pris en charge |
| `10.10.7` | `10.10.7` | `ghcr.io/appscode-images/mariadb:10.10.7-jammy` | Ubuntu Jammy | Pris en charge |
| `10.11.6` | `10.11.6` | `ghcr.io/appscode-images/mariadb:10.11.6-jammy` | Ubuntu Jammy | Pris en charge |
| `11.0.4` | `11.0.4` | `ghcr.io/appscode-images/mariadb:11.0.4-jammy` | Ubuntu Jammy | Pris en charge |
| `11.1.3` | `11.1.3` | `ghcr.io/appscode-images/mariadb:11.1.3-jammy` | Ubuntu Jammy | Pris en charge |
| `11.2.2` | `11.2.2` | `ghcr.io/appscode-images/mariadb:11.2.2-jammy` | Ubuntu Jammy | Pris en charge |
| `11.3.2` | `11.3.2` | `ghcr.io/appscode-images/mariadb:11.3.2-jammy` | Ubuntu Jammy | Pris en charge |
| `11.4.3` | `11.4.3` | `ghcr.io/appscode-images/mariadb:11.4.3-noble` | Ubuntu Noble | Pris en charge |
| `11.5.2` | `11.5.2` | `ghcr.io/appscode-images/mariadb:11.5.2-noble` | Ubuntu Noble | Pris en charge |
| `11.6.2` | `11.6.2` | `ghcr.io/appscode-images/mariadb:11.6.2-noble` | Ubuntu Noble | Pris en charge |
| `11.8.5` | `11.8.5` | `ghcr.io/appscode-images/mariadb:11.8.5-noble` | Ubuntu Noble | Version LTS épinglée pour MaxScale |
| `12.1.2` | `12.1.2` | `ghcr.io/appscode-images/mariadb:12.1.2-noble` | Ubuntu Noble | Pris en charge |
| `12.3.2` | `12.3.2` | `ghcr.io/appscode-images/mariadb:12.3.2-noble` | Ubuntu Noble | Version par défaut `v2026.11.15` |

## 3. Matrice des topologies MariaDB

| Topologie | Champ de topologie | Version de référence | Réplication | Écriture / Lecture | Haute disponibilité |
| :--- | :--- | :--- | :--- | :--- | :--- |
| Autonome | *(omis)* | `12.3.2` | Aucune | 1 nœud RW | Redémarrage du pod unique |
| Galera Cluster | `spec.topology.mode: GaleraCluster` | `12.3.2` | Virtuellement synchrone (`wsrep`) | Multi-primaire sur tous les nœuds | Quorum automatique (`>= 3` nœuds) |
| Réplication MaxScale | `spec.topology.mode: MariaDBReplication` | `11.8.5` LTS | Asynchrone par binlog GTID | 1 primaire RW, réplicas RO | Bascule automatique par MaxScale |
| Galera distribué | `spec.distributed: true` (Galera multi-cluster OCM) | `12.3.2` | Virtuellement synchrone inter-clusters | Multi-primaire multi-sites | Quorum réparti sur clusters OCM |

## 4. Matrice des fonctionnalités prises en charge

| Fonctionnalité | Disponibilité | Composant principal |
| :--- | :--- | :--- |
| Stockage persistant et éphémère | Oui | `PetSet`, PVC ou `emptyDir` |
| Initialisation par script (`.sql`, `.sql.gz`, `.sh`) et Git-Sync | Oui | `spec.init.script` |
| Configuration `my.cnf` et `PodTemplate` | Oui | `spec.configuration`, `spec.podTemplate` |
| Registre privé et RBAC personnalisé | Oui | `imagePullSecrets`, `serviceAccountName` |
| Chiffrement TLS et rotation de secrets | Oui | `cert-manager`, `ReconfigureTLS`, `RotateAuth` |
| Sauvegarde logique instantanée et planifiée | Oui | KubeStash (`mariadb-addon`) et Stash |
| Archivage continu et reprise PITR | Oui | `MariaDBArchiver` (`wal-g`), S3 et NFS |
| Branchement copy-on-write (mono et multi-cluster) | Oui | KubeDB Courier (`Branch`) sur Ceph RBD |
| Autoscaling calcul et stockage | Oui | `MariaDBAutoscaler`, `storage-metrics-server` |
| Supervision Prometheus et tableaux Grafana | Oui | `mysqld_exporter`, Panopticon, `grafana-operator` |

## Sections associées

| Thème | Page |
| :--- | :--- |
| Déployer un cluster Galera | [Déployer un cluster MariaDB Galera](../../02-guides-pratiques/deploiement/deployer-cluster-galera.md) |
| Déployer la réplication MaxScale | [Déployer la réplication avec MaxScale](../../02-guides-pratiques/deploiement/deployer-replication-avec-maxscale.md) |
| Consulter les champs CRD complets | [Spécification MariaDB et AppBinding](../configuration/specification-mariadb-et-appbinding.md) |
| Étudier le choix des topologies et versions | [ADR-001 Topologies et épinglage de version](../../04-explications/decisions-architecture/adr-001-topologie-clustering-et-epinglage-lts.md) |
