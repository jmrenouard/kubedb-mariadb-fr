# Matrice de compatibilité, sous-charts et versions MySQL/MariaDB (v2026.11.15)

Référence de compatibilité Kubernetes, des 16 sous-charts du chart unifié
`kubedb`, de la parité MySQL/MariaDB et du catalogue `MySQLVersion` pour
KubeDB `v2026.11.15`.

## 1. Métadonnées du chart unifié et prérequis cluster

KubeDB `v2026.11.15` regroupe le plan de contrôle et les catalogues dans un
chart Helm OCI unique.

| Paramètre | Valeur `v2026.11.15` | Remarque |
| :--- | :--- | :--- |
| Dépôt OCI | `oci://ghcr.io/appscode-charts/kubedb` | Chart unifié officiel (remplace les charts séparés hérités `v0.16.x`) |
| `apiVersion` Helm | `v2` | Requis par Helm 3 |
| `version` / `appVersion` | `v2026.11.15` | Date de publication : `2026-11-14` |
| `kubeVersion` minimale | `>= 1.26.0-0` | Version Kubernetes requise sur le cluster cible |
| Type de chart | `application` | Déploiement standard dans l'espace de noms `kubedb` |
| Annotation OpenShift | `charts.openshift.io/name: kubedb` | Compatibilité Red Hat OpenShift |
| Mainteneur officiel | `appscode` (`support@appscode.com`) | Sources publiques : `https://github.com/kubedb` |

## 2. Inventaire des 16 sous-charts (`Chart.yaml`)

Le tableau suivant répertorie les 16 dépendances déclarées dans le chart
unifié `kubedb` `v2026.11.15` et leur état d'activation par défaut.

| Sous-chart | Version | Source | Condition d'activation | Défaut | Rôle pour MySQL et MariaDB |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `petset` | `v2026.9.18` | `oci://ghcr.io/appscode-charts` | `petset.enabled` | `true` | Contrôleur `PetSet` et `PlacementPolicy` (`apps.k8s.appscode.com/v1`) pour les pods de base de données |
| `operator-shard-manager` | `v2026.6.22` | `oci://ghcr.io/appscode-charts` | `operator-shard-manager.enabled` | `false` | Partitionnement multi-shard des contrôleurs opérateur (`--shard-config`) |
| `sidekick` | `v2026.6.22` | `oci://ghcr.io/appscode-charts` | `sidekick.enabled` | `true` | Gestion du cycle de vie des conteneurs sidecar |
| `supervisor` | `v2026.2.16` | `oci://ghcr.io/appscode-charts` | `supervisor.enabled` | `false` | Exécution des `Recommendation` selon `MaintenanceWindow` et `ApprovalPolicy` |
| `kubedb-crd-manager` | `v0.24.0` | Chart interne (`kubedb-crd-manager`) | `kubedb-crd-manager.enabled` | `true` | Installation et gestion des CRD `kubedb.com`, `catalog`, `ops`, `autoscaling` et `schema` |
| `kubedb-provisioner` | `v0.69.0` | Chart interne (`kubedb-provisioner`) | `kubedb-provisioner.enabled` | `true` | Contrôleur principal réconciliant `MySQL`, `MariaDB`, `PetSet`, Services, Secrets et `AppBinding` |
| `kubedb-ops-manager` | `v0.56.0` | Chart interne (`kubedb-ops-manager`) | `kubedb-ops-manager.enabled` | `true` | Réconciliation de `MySQLOpsRequest` et `MariaDBOpsRequest`, et génération de `Recommendation` |
| `kubedb-autoscaler` | `v0.54.0` | Chart interne (`kubedb-autoscaler`) | `kubedb-autoscaler.enabled` | `true` | Réconciliation de `MySQLAutoscaler` et `MariaDBAutoscaler` (calcul et stockage) |
| `kubedb-schema-manager` | `v0.45.0` | Chart interne (`kubedb-schema-manager`) | `kubedb-schema-manager.enabled` | `false` | Gestion déclarative de `MySQLDatabase` (`schema.kubedb.com/v1alpha1`) et intégration KubeVault |
| `kubedb-webhook-server` | `v0.45.0` | Chart interne (`kubedb-webhook-server`) | `kubedb-webhook-server.enabled` | `true` | Webhooks d'admission de mutation et validation (`:8443`) pour KubeDB et ses CRD |
| `kubedb-metrics` | `v2026.11.15` | Chart interne (`kubedb-metrics`) | `kubedb-metrics.enabled` | `false` | Extension de métriques et ressources `MetricsConfiguration` |
| `kubedb-catalog` | `v2026.11.15` | Chart interne (`kubedb-catalog`) | `kubedb-catalog.enabled` | `true` | Publication des catalogues `MySQLVersion` et `MariaDBVersion` filtrés par `featureGates` |
| `kubedb-kubestash-catalog` | `v2026.11.15` | Chart interne (`kubedb-kubestash-catalog`) | `kubedb-kubestash-catalog.enabled` | `true` | Publication des tâches de sauvegarde et restauration KubeStash pour MySQL et MariaDB |
| `kubedb-gitops` | `v0.17.0` | Chart interne (`kubedb-gitops`) | `kubedb-crd-manager.installGitOpsCRDs` | Selon flag | Traduction déclarative des modifications GitOps en objets `OpsRequest` |
| `kubedb-courier` | `v0.9.0` | Chart interne (`kubedb-courier`) | `kubedb-courier.enabled` | `false` | Branchement copy-on-write (`Branch`, `BranchWork`) et migration CDC (`MySQLMigration`, `MariaDBMigration`) |
| `ace-user-roles` | `v2026.6.12` | `oci://ghcr.io/appscode-charts` | `ace-user-roles.enabled` | `true` | Création des `ClusterRole` standards (`kubedb`, `appcatalog`, `audit`, `license-proxyserver`, `metrics`) |

## 3. Parité des opérateurs MySQL et MariaDB (`v2026.11.15`)

### Versions des composants et plugins

| Catégorie | MySQL (`kubedb/mysql v0.62.0`) | MariaDB (`kubedb/mariadb v0.53.0`) |
| :--- | :--- | :--- |
| Contrôleur moteur | `kubedb/mysql v0.62.0` | `kubedb/mariadb v0.53.0` |
| Archiveur PITR (`wal-g`) | `kubedb/mysql-archiver v0.30.0` | `kubedb/mariadb-archiver v0.29.0` |
| Coordinateur cluster | `kubedb/mysql-coordinator v0.47.0` | `kubedb/mariadb-coordinator v0.49.0` |
| Plugin instantané CSI | `kubedb/mysql-csi-snapshotter-plugin v0.30.0` | `kubedb/mariadb-csi-snapshotter-plugin v0.29.0` |
| Plugin sauvegarde Restic | `kubedb/mysql-restic-plugin v0.32.0` | `kubedb/mariadb-restic-plugin v0.27.0` |
| Composants spécifiques | `kubedb/mysql-router-init v0.47.0`, `kubedb/xtrabackup-restic-plugin v0.17.0` | Proxy `docker.io/mariadb/maxscale` (via `MariaDBVersion`) |
| Composants cœur partagés | `apimachinery v0.69.0`, `cli v0.69.0`, `provisioner v0.69.0`, `ops-manager v0.56.0`, `autoscaler v0.54.0`, `webhook-server v0.45.0`, `schema-manager v0.45.0`, `crd-manager v0.24.0`, `courier v0.9.0`, `migrator v0.9.0`, `gitops v0.17.0`, `db-client-go v0.24.0`, `kubedb-manifest-plugin v0.32.0`, `replication-mode-detector v0.56.0`, `ui-server v0.45.0`, `kubedb-verifier v0.20.0`, `provider-{aws,azure,gcp} v0.30.0` | Identiques (plan de contrôle unifié) |

### Matrice fonctionnelle MySQL contre MariaDB

| Dimension | Opérateur MySQL | Opérateur MariaDB |
| :--- | :--- | :--- |
| Feature Gate par défaut | `global.featureGates.MySQL: true` | `global.featureGates.MariaDB: true` |
| Ressources CRD dédiées | `MySQL`, `MySQLVersion`, `MySQLOpsRequest`, `MySQLAutoscaler`, `MySQLMigration`, `MySQLDatabase` | `MariaDB`, `MariaDBVersion`, `MariaDBOpsRequest`, `MariaDBAutoscaler`, `MariaDBMigration`, `MariaDBArchiver` |
| Gestion déclarative de schémas | `MySQLDatabase` (`schema.kubedb.com/v1alpha1`) avec `kubedb-schema-manager` et KubeVault | Non disponible en CRD dédié |
| Topologies haute disponibilité | Autonome, `GroupReplication`, `InnoDBCluster` (MySQL Router), `SemiSynchronous`, réplicas de lecture (`ReadReplicas`) | Autonome, `GaleraCluster`, Galera distribué multi-cluster OCM (`spec.distributed: true`), `MariaDBReplication` avec MaxScale |
| Opérations Jour-2 | Mise à jour de version, mise à l'échelle verticale/horizontale, extension volume, reconfiguration, TLS (`cert-manager`), rotation auth, `ArchiverRestore` | Identiques (avec option de sélection de modèle de service primaire pour MaxScale) |
| Sauvegarde et PITR | Stash / KubeStash (instantané, planifié), archivage continu `wal-g`, initialisation par instantané ou script (`.sql`, `.sql.gz`, `.sh`) | Identiques (avec `MariaDBArchiver` sur S3 ou NFS) |
| Supervision Prometheus | Découverte Prometheus intégrée et Prometheus Operator (`mysqld_exporter`) | Identiques (plus Panopticon et `GrafanaDashboard`) |
| Scripts de miroir air-gapped | `catalog/scripts/operator` et `catalog/scripts/mysql` | `catalog/scripts/operator` et `catalog/scripts/mariadb` (plus `proxies.dockerHub` pour MaxScale) |
| Sous-commandes `kubectl-dba` | `connect mysql`, `debug mysql`, `exec mysql`, `data {insert,verify,drop} mysql`, `remote-config mysql` | `connect mariadb`, `debug mariadb`, `exec mariadb`, `data {insert,verify,drop} mariadb` |

## 4. Catalogue complet `MySQLVersion` (15 entrées)

Le catalogue `MySQLVersion` (`catalog.kubedb.com/v1alpha1`) publie 15 versions
actives en `v2026.11.15`, de `5.7.42-debian` à `9.7.1`. La version de référence
des déploiements rapides est `9.7.1`.

| Nom CRD (`metadata.name`) | Version (`spec.version`) | Distribution | Image conteneur (`DB_IMAGE`) | Base OS / Variante |
| :--- | :--- | :--- | :--- | :--- |
| `5.7.42-debian` | `5.7.42` | `Official` | `ghcr.io/appscode-images/mysql:5.7.42-debian` | Debian |
| `5.7.44` | `5.7.44` | `Official` | `ghcr.io/appscode-images/mysql:5.7.44-oracle` | Oracle Linux |
| `8.0.31-innodb` | `8.0.31` | `MySQL` | `ghcr.io/appscode-images/mysql:8.0.31-oracle` | Oracle Linux (InnoDB Cluster) |
| `8.0.35` | `8.0.35` | `Official` | `ghcr.io/appscode-images/mysql:8.0.35-oracle` | Oracle Linux |
| `8.0.36` | `8.0.36` | `Official` | `ghcr.io/appscode-images/mysql:8.0.36-debian` | Debian |
| `8.1.0` | `8.1.0` | `Official` | `ghcr.io/appscode-images/mysql:8.1.0-oracle` | Oracle Linux |
| `8.2.0` | `8.2.0` | `Official` | `ghcr.io/appscode-images/mysql:8.2.0-oracle` | Oracle Linux |
| `8.4.2` | `8.4.2` | `Official` | `ghcr.io/appscode-images/mysql:8.4.2-oracle` | Oracle Linux |
| `8.4.3` | `8.4.3` | `Official` | `ghcr.io/appscode-images/mysql:8.4.3-oracle` | Oracle Linux |
| `8.4.8` | `8.4.8` | `Official` | `ghcr.io/appscode-images/mysql:8.4.8-oracle` | Oracle Linux |
| `9.0.1` | `9.0.1` | `Official` | `ghcr.io/appscode-images/mysql:9.0.1-oracle` | Oracle Linux |
| `9.1.0` | `9.1.0` | `Official` | `ghcr.io/appscode-images/mysql:9.1.0-oracle` | Oracle Linux |
| `9.4.0` | `9.4.0` | `Official` | `ghcr.io/appscode-images/mysql:9.4.0-oracle` | Oracle Linux |
| `9.6.0` | `9.6.0` | `Official` | `ghcr.io/appscode-images/mysql:9.6.0-oracle` | Oracle Linux |
| `9.7.1` | `9.7.1` | `Official` | `ghcr.io/appscode-images/mysql:9.7.1-oracle` | Oracle Linux (référence `v2026.11.15`) |

Le détail des 15 entrées `MariaDBVersion` (`10.4.32` à `12.3.2`) figure dans
le [catalogue MariaDBVersion](matrice-crd-et-catalogue-versions.md).

## 5. Synthèse des notes de version (`v2026.11.15` et `ACE v2026.11.30`)

### Évolutions clés de KubeDB `v2026.11.15` (2026-11-14)

| Composant | Version | Changements notables |
| :--- | :--- | :--- |
| `kubedb/apimachinery` | `v0.69.0` | Attribution par défaut UID/GID/`fsGroup` depuis les plages SCC OpenShift, mise en cache OpenShift par `RESTMapper`, fonction auto-reconfigure MySQL, restriction des alias de service partagés, ajout de l'opération `ArchiverRestore` MySQL |
| `kubedb/mysql` | `v0.62.0` | Identifiants de sécurité OpenShift par défaut, auto-reconfigure MySQL, correctif Enterprise Reconfig, ajout de `ArchiverRestore` |
| `kubedb/mysql-archiver` | `v0.30.0` | Rotation périodique des binlogs sur intervalle pour garantir l'archivage continu |
| `kubedb/mariadb` | `v0.53.0` | Identifiants de sécurité OpenShift par défaut, option d'ignorer le modèle de service primaire pour MaxScale ou MariaDB, auto-reconfigure MariaDB, ressources par défaut de l'exportateur en mise à l'échelle verticale, `ArchiverRestore` et restauration sur place |
| `kubedb/mariadb-archiver` | `v0.29.0` | Empêche le rejeu de rapporter un succès sur des binlogs non appliqués, mise à jour Go `1.27`, Kubernetes `1.37` et `debian:13` |
| `kubedb/installer` | `v2026.11.15` | Activation des bases open source dans les licences DBaaS, suppression du drapeau `recoverToLatest`, mise à jour de l'image Docker MySQL Init |
| `kubedb/cli` (`kubectl-dba`) | `v0.69.0` | Ajout de la prise en charge des groupes de basculement `dc-dr-failover-group` |
| `kubedb/courier` | `v0.9.0` | Ajout des moteurs de branchement Microsoft SQL Server, Kafka distribué et Neo4j (en plus de MySQL, MariaDB et PostgreSQL) |
| `kubedb/migrator` | `v0.9.0` | Compilation sur Go `1.27`, Kubernetes `1.37` et `debian:13` |
| `kubedb/ops-manager` | `v0.56.0` | Enregistrement du moteur de recommandations Milvus et du webhook `OracleOpsRequest` |
| `kubedb/webhook-server` | `v0.45.0` | Enregistrement du webhook Etcd |

### Note sur la plateforme compagnon `ACE v2026.11.30` (2026-10-17)

La publication plateforme AppsCode Enterprise (`ACE v2026.11.30`) accompagne
l'écosystème KubeDB avec les composants suivants :

| Composant ACE | Version | Changement principal |
| :--- | :--- | :--- |
| `appscode-cloud/b3` | `v2026.11.30` | Publication alignée de la plateforme |
| `appscode-cloud/installer` | `v2026.11.30` | Installeur plateforme ACE |
| `appscode-cloud/ui-wizards` | `v0.39.0` | Assistants d'interface ACE |
| `kmodules/image-packer` | `v2026.11.30` | Empaquetage des images plateforme |
| `kmodules/resource-metadata` | `v0.51.0` | Mise à jour du profil cluster et suppression de l'affectation dépréciée `SelfLink` |
| `kubeops/installer` | `v2026.11.30` | Installeur KubeOps |
| `kubeops/ui-server` | `v0.9.0` | Serveur d'interface KubeOps |
| `kubepack/lib-app` | `v0.27.0` | Bibliothèque applicative KubePack |

## 6. Résumé des moteurs pris en charge

Le chart `kubedb` `v2026.11.15` expose 32 clés sous `global.featureGates` (7
activées par défaut et 25 désactivées). L'index des guides officiels recense
27 moteurs documentés.

| Catégorie | Moteurs |
| :--- | :--- |
| Activés par défaut (`true`, 7 moteurs) | `Elasticsearch`, `Kafka`, `MariaDB`, `MongoDB`, `MySQL`, `Postgres`, `Redis` |
| Désactivés par défaut (`false`, 25 moteurs) | `Aerospike`, `Cassandra`, `ClickHouse`, `DB2`, `DocumentDB`, `Druid`, `Etcd`, `HanaDB`, `Hazelcast`, `Ignite`, `Memcached`, `Milvus`, `MSSQLServer`, `Neo4j`, `Oracle`, `PerconaXtraDB`, `PgBouncer`, `Pgpool`, `ProxySQL`, `Qdrant`, `RabbitMQ`, `Singlestore`, `Solr`, `Weaviate`, `ZooKeeper` |

## 7. Support officiel et contribution

| Canal | Destination | Usage |
| :--- | :--- | :--- |
| Contact AppsCode | [appscode.com/contact](https://appscode.com/contact/) | Support technique et échanges produit |
| Licences et ventes | `sales@appscode.com` | Achat de licence commerciale ou extension de période d'essai |
| Support mainteneur | `support@appscode.com` | Contact technique déclaré dans `Chart.yaml` |
| Anomalies et demandes | [github.com/kubedb/project/issues/new](https://github.com/kubedb/project/issues/new) | Signalement de bogue et demande de fonctionnalité |
| Annonces produit | [twitter.com/KubeDB](https://twitter.com/KubeDB) | Annonces de versions et partages communautaires |

## Sections associées

| Thème | Page |
| :--- | :--- |
| Catalogue MariaDBVersion et topologies MariaDB | [Matrice des CRD et catalogue MariaDBVersion](matrice-crd-et-catalogue-versions.md) |
| Valeurs Helm, featureGates et proxies air-gapped | [Valeurs Helm, Feature Gates et paramètres air-gapped](../configuration/valeurs-helm-et-feature-gates-operateur.md) |
| Architecture modulaire du plan de contrôle | [Architecture globale de l'opérateur KubeDB](../../04-explications/vue-architecture/architecture-operateur-kubedb-mysql-mariadb.md) |
