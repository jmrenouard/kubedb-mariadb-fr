# Spécifications des CRD MySQL, MySQLVersion, MySQLDatabase et OpsRequest

Référence des ressources personnalisées MySQL sous KubeDB `v2026.11.15` :
`MySQL`, `MySQLVersion`, `AppBinding`, `MySQLOpsRequest`, `MySQLAutoscaler`,
`MySQLDatabase`, `MySQLMigration` et parité avec MariaDB.

## 1. Spécification `MySQL` (`kubedb.com/v1`)

Les opérateurs KubeDB `<= v2024.6.4` utilisent l'API héritée
`kubedb.com/v1alpha2` avec le champ `spec.terminationPolicy`. La version
courante utilise `kubedb.com/v1` et `spec.deletionPolicy`.

| Champ | Type | Requis | Défaut | Description |
| :--- | :--- | :--- | :--- | :--- |
| `spec.version` | `string` | Oui | — | Nom de la ressource `MySQLVersion` (par exemple `"9.7.1"` ou `"8.4.8"`) |
| `spec.replicas` | `int32` | Non | `1` | Nombre de pods MySQL (3 recommandés en `GroupReplication`) |
| `spec.topology.mode` | `string` | Non | — | Mode haute disponibilité : `GroupReplication` (protégé par `PodDisruptionBudget`) |
| `spec.topology.group.name` | `string` | Non | Auto | Identifiant UUID v4 du groupe de réplication |
| `spec.authSecret.name` | `string` | Non | `<name>-auth` | Secret contenant les identifiants `root` (`username`/`password`). Un Secret fourni par l'utilisateur reste non géré |
| `spec.authSecret.kind` | `string` | Non | `Secret` | Type de ressource d'authentification |
| `spec.storageType` | `string` | Non | `Durable` | `Durable` (PVC via `PetSet`) ou `Ephemeral` (`emptyDir`, sans `spec.storage`) |
| `spec.storage.storageClassName` | `string` | Si `Durable` | Classe défaut | Nom de la `StorageClass` Kubernetes (`""` demande un PV sans classe) |
| `spec.storage.accessModes` | `[]string` | Si `Durable` | — | Modes d'accès PVC (par exemple `ReadWriteOnce`) |
| `spec.storage.resources.requests.storage` | `Quantity` | Si `Durable` | — | Capacité demandée par PVC. Ne pas définir `limits` |
| `spec.init.script` | `VolumeSource` | Non | — | Exécute par ordre alphabétique les fichiers `.sh`, `.sql` et `.sql.gz` à la racine (sous-dossiers ignorés) |
| `spec.configuration.secretName` | `string` | Non | — | Nom du Secret contenant les fichiers de configuration MySQL |
| `spec.configuration.inline` | `map[string]string` | Non | — | Fichiers `.cnf` déclarés en ligne (par exemple clé `my.cnf`) |
| `spec.requireSSL` | `bool` | Non | `false` | Force TLS/SSL sur toutes les connexions TCP/IP (socket Unix conservé) |
| `spec.tls.issuerRef` | `ObjectRef` | Si TLS | — | Référence cert-manager (`apiGroup: cert-manager.io`, `kind`: `Issuer` ou `ClusterIssuer`, `name`) |
| `spec.tls.certificates[]` | `[]object` | Non | — | Alias `server`, `client`, `metrics-exporter` (`secretName` défaut `<db>-<alias>-cert`, `subject`, `duration`, `renewBefore`, `dnsNames`, `ipAddresses`, `uriSANs`, `emailSANs`) |
| `spec.monitor` | `object` | Non | — | Supervision Prometheus (`agent`: `prometheus.io/operator` ou `prometheus.io/builtin`, `prometheus.serviceMonitor.{labels,interval}`) |
| `spec.podTemplate` | `object` | Non | — | Personnalisation `metadata.annotations`, `controller.annotations` (`PetSet`) et `spec.*` |
| `spec.serviceTemplates[]` | `[]object` | Non | — | Modèles de Services (`alias: primary`, `metadata.annotations`, `spec.{type,ports,clusterIP,externalIPs,loadBalancerIP,loadBalancerSourceRanges,externalTrafficPolicy,healthCheckNodePort,sessionAffinityConfig}`) |
| `spec.allowedReadReplicas.namespaces.from` | `string` | Non | `Same` | Politique d'espaces de noms autorisés pour les réplicas de lecture |
| `spec.allowedSchemas.namespaces.from` | `string` | Non | `Same` | Politique d'espaces de noms autorisés pour les schémas `MySQLDatabase` |
| `spec.useAddressType` | `string` | Non | `DNS` | Type d'adresse réseau interne utilisé par le cluster |
| `spec.halted` | `bool` | Non | `false` | Arrête les charges (`PetSet`, Services), conserve `MySQL`, PVC et Secrets, et bascule `deletionPolicy` sur `Halt` |
| `spec.deletionPolicy` | `string` | Non | `Delete` | Politique de suppression : `DoNotTerminate`, `Halt`, `Delete` ou `WipeOut` |

### Contraintes de `spec.podTemplate` et politique de suppression

- **Variables d'environnement interdites dans `containers[].env` :**
  `MYSQL_ROOT_PASSWORD`, `MYSQL_ALLOW_EMPTY_PASSWORD`,
  `MYSQL_RANDOM_ROOT_PASSWORD` et `MYSQL_ONETIME_PASSWORD`. Le webhook
  `mysql.validators.kubedb.com` rejette tout manifeste qui les contient.
- **Champs immuables après création :** `apiVersion`, `kind`, `name`,
  `namespace`, `spec.authSecret`, `spec.init`, `spec.storageType`,
  `spec.storage`, `spec.podTemplate.spec.nodeSelector` et
  `spec.podTemplate.spec.env`.
- **Compte de service (`serviceAccountName`) :** si le compte existe déjà,
  KubeDB le réutilise sans gérer son RBAC. Sinon, KubeDB crée le
  `ServiceAccount`, le `Role` et le `RoleBinding`.
- **Capacité noyau `SYS_NICE` :** ajoutez `capabilities.add: ["SYS_NICE"]` et
  `drop: ["ALL"]` sur le conteneur `mysql` pour corriger l'erreur
  `mbind: Operation not permitted`.

| Comportement lors de `kubectl delete mysql` | `DoNotTerminate` | `Halt` | `Delete` (défaut) | `WipeOut` |
| :--- | :---: | :---: | :---: | :---: |
| Bloquer la suppression via webhook | Oui | Non | Non | Non |
| Supprimer le `PetSet` | Non | Oui | Oui | Oui |
| Supprimer les `Service` | Non | Oui | Oui | Oui |
| Supprimer les `PVC` | Non | Non | Oui | Oui |
| Supprimer les `Secret` | Non | Non | Non | Oui |
| Supprimer les instantanés | Non | Non | Non | Oui |

Schéma YAML valide `MySQL` (`kubedb.com/v1`) avec capacité `SYS_NICE` :

```yaml
# Valid MySQL v1 manifest with GroupReplication, TLS, and minimal SYS_NICE capability.
apiVersion: kubedb.com/v1
kind: MySQL
metadata:
  name: mysql-prod
  namespace: demo
spec:
  version: "9.7.1"
  replicas: 3
  topology:
    mode: GroupReplication
  storageType: Durable
  storage:
    storageClassName: "standard"
    accessModes:
      - ReadWriteOnce
    resources:
      requests:
        storage: 10Gi
  requireSSL: true
  tls:
    issuerRef:
      apiGroup: cert-manager.io
      kind: Issuer
      name: mysql-issuer
    certificates:
      - alias: server
        dnsNames:
          - localhost
        ipAddresses:
          - "127.0.0.1"
  configuration:
    inline:
      my.cnf: |
        [mysqld]
        max_connections = 500
  podTemplate:
    spec:
      containers:
        - name: mysql
          securityContext:
            capabilities:
              add: ["SYS_NICE"]
              drop: ["ALL"]
          resources:
            requests:
              cpu: "500m"
              memory: "1Gi"
            limits:
              cpu: "1"
              memory: "2Gi"
  deletionPolicy: Delete
```

## 2. Spécification `MySQLVersion` (`catalog.kubedb.com/v1alpha1`)

Ressource de portée cluster associant chaque identifiant `spec.version` aux
images conteneur et aux règles de mise à jour.

| Champ | Type | Requis | Défaut | Description |
| :--- | :--- | :--- | :--- | :--- |
| `metadata.name` | `string` | Oui | — | Nom référencé dans `MySQL.spec.version` (format `{version}-{tag}`) |
| `spec.version` | `string` | Oui | — | Version MySQL amont embarquée dans l'image |
| `spec.distribution` | `string` | Non | `Official` | Distribution MySQL (`Official` ou `MySQL`) |
| `spec.deprecated` | `bool` | Non | `false` | Bloque la création de nouvelles instances si `true` |
| `spec.db.image` | `string` | Oui | — | Image du serveur MySQL pour le `PetSet` |
| `spec.coordinator.image` | `string` | Non | — | Image du coordinateur MySQL (`mysql-coordinator`) |
| `spec.exporter.image` | `string` | Oui | — | Image de l'exportateur Prometheus (`mysqld-exporter`) |
| `spec.initContainer.image` | `string` | Oui | — | Image d'initialisation (`mysql-init`, supprime `lost+found`) |
| `spec.replicationModeDetector.image` | `string` | Si GR | — | Image détectant le nœud primaire en `GroupReplication` |
| `spec.tools.image` | `string` | Non | — | Image d'outils de sauvegarde et initialisation par instantané |
| `spec.stash.addon` | `object` | Non | — | Noms des tâches Stash (`backupTask.name`, `restoreTask.name`) |
| `spec.podSecurityPolicies.databasePolicyName` | `string` | Oui | `mysql-db` | Nom de la politique de sécurité pod requise |
| `spec.updateConstraints.allowlist` | `object` | Non | — | Plages de mise à jour autorisées (`groupReplication[]`, `standalone[]`) |
| `spec.updateConstraints.denylist` | `object` | Non | — | Plages de mise à jour interdites (`groupReplication[]`, `standalone[]`) |

## 3. Spécification `AppBinding` (`appcatalog.appscode.com/v1alpha1`)

KubeDB crée un objet `AppBinding` automatique sans section `status` pour
chaque ressource `MySQL`.

| Champ | Type | Description |
| :--- | :--- | :--- |
| `spec.type` | `string` | Format `<groupe>/<ressource>` : `kubedb.com/mysql` |
| `spec.version` | `string` | Version MySQL associée (par exemple `"9.7.1"`) |
| `spec.secret.name` | `string` | Secret dans le même espace de noms avec les clés `username` et `password` |
| `spec.clientConfig.service` | `object` | Service interne Kubernetes (`name`, `path: /`, `port: 3306`, `scheme: mysql`) |
| `spec.clientConfig.url` | `string` | URL `[scheme://]host:port/[path]` sans identifiants, fragments `#` ni paramètres `?` |
| `spec.clientConfig.caBundle` | `[]byte` | Certificat CA encodé PEM validant le certificat serveur TLS |
| `spec.clientConfig.insecureSkipTLSVerify` | `bool` | Désactive la vérification TLS (déconseillé en production) |
| `spec.parameters` | `object` | Paramètres `StashAddon` (`backupTask`, `restoreTask`, arguments `--all-databases --set-gtid-purged=OFF`) |

Variables résolues depuis `spec.type` pour `BackupBlueprint` :
`TARGET_APP_GROUP` (`kubedb.com`), `TARGET_APP_RESOURCE` (`mysql`) et
`TARGET_APP_TYPE` (`kubedb.com/mysql`).

## 4. Spécification `MySQLOpsRequest` (`ops.kubedb.com/v1alpha1`)

Exécute une seule opération d'administration à la fois sur un objet `MySQL`.
Ne soumettez jamais deux `MySQLOpsRequest` simultanés sur la même instance.

| Champ | Type | Description |
| :--- | :--- | :--- |
| `spec.databaseRef.name` | `string` | Nom de la ressource `MySQL` cible dans le même espace de noms |
| `spec.type` | `string` | `UpdateVersion` (`Upgrade`), `HorizontalScaling`, `VerticalScaling`, `VolumeExpansion`, `Restart`, `Reconfigure`, `ReconfigureTLS`, `RotateAuth`, `ArchiverRestore` |
| `spec.updateVersion.targetVersion` | `string` | Nom de la `MySQLVersion` cible (aucun retour à une version antérieure pris en charge) |
| `spec.horizontalScaling.member` | `int32` | Nombre cible total de membres du cluster MySQL après mise à l'échelle |
| `spec.verticalScaling.mysql.resources` | `ResourceRequirements` | Requêtes et limites CPU/mémoire du conteneur `mysql` |
| `spec.verticalScaling.exporter.resources` | `ResourceRequirements` | Requêtes et limites CPU/mémoire du conteneur `exporter` |
| `spec.verticalScaling.mode` | `string` | `Restart` (défaut, redémarrage des pods) ou `InPlace` (redimensionnement via `pods/resize` avec repli automatique vers `Restart`) |
| `status.phase` | `string` | Phase globale : `Successful`, `Failed` ou `Denied` |
| `status.observedGeneration` | `int64` | Dernière génération de spécification traitée par le contrôleur |
| `status.conditions[]` | `[]Condition` | Conditions (`Progressing`, `Successful`, `HaltDatabase`, `ResumeDatabase`, `Failure`, `Scaling`, `VerticalScaling`, `HorizontalScaling`, `Updating`, `UpdateVersion`) avec `status` (`True`, `False`, `Unknown`) et `reason` |

Schéma YAML valide `MySQLOpsRequest` (`VerticalScaling` en mode `InPlace`) :

```yaml
# Valid MySQLOpsRequest performing in-place vertical scaling on mysql and exporter.
apiVersion: ops.kubedb.com/v1alpha1
kind: MySQLOpsRequest
metadata:
  name: my-ops-vscale
  namespace: demo
spec:
  databaseRef:
    name: mysql-prod
  type: VerticalScaling
  verticalScaling:
    mode: InPlace
    mysql:
      resources:
        requests:
          cpu: "700m"
          memory: "1200Mi"
        limits:
          cpu: "1"
          memory: "2Gi"
    exporter:
      resources:
        requests:
          cpu: "100m"
          memory: "128Mi"
        limits:
          cpu: "200m"
          memory: "256Mi"
```

## 5. Spécification `MySQLAutoscaler` (`autoscaling.kubedb.com/v1alpha1`)

Pilote l'ajustement automatique CPU/mémoire et l'extension des volumes PVC
d'une instance `MySQL`.

| Champ | Type | Défaut | Description |
| :--- | :--- | :--- | :--- |
| `spec.databaseRef.name` | `string` | — | Nom de la ressource `MySQL` cible |
| `spec.compute.mysql.trigger` | `string` | `"Off"` | Active (`"On"`) ou désactive (`"Off"`) l'autoscaling calcul |
| `spec.compute.mysql.minAllowed` / `maxAllowed` | `ResourceList` | Aucune borne | Bornes minimales et maximales de recommandations CPU et mémoire |
| `spec.compute.mysql.controlledResources` | `[]string` | `["cpu", "memory"]` | Ressources ajustées : `"cpu"` et `"memory"` |
| `spec.compute.mysql.containerControlledValues` | `string` | — | Portée de contrôle : `"RequestsAndLimits"` ou `"RequestsOnly"` |
| `spec.compute.mysql.resourceDiffPercentage` | `int32` | — | Écart minimal en pourcentage déclenchant une mise à l'échelle |
| `spec.compute.mysql.podLifeTimeThreshold` | `Duration` | — | Durée minimale de vie d'au moins un pod avant déclenchement |
| `spec.compute.mysql.InMemoryScalingThreshold` | `int32` | — | Pourcentage mémoire alloué à `inMemorySizeGB` (variante Percona) |
| `spec.storage.mysql.trigger` | `string` | `"Off"` | Active (`"On"`) ou désactive (`"Off"`) l'autoscaling stockage |
| `spec.storage.mysql.usageThreshold` | `int32` | — | Seuil d'utilisation disque en pourcentage déclenchant l'extension |
| `spec.storage.mysql.scalingThreshold` | `int32` | — | Pourcentage d'augmentation de capacité appliqué par extension |
| `spec.storage.mysql.expansionMode` | `string` | `"Online"` | Mode d'extension volume (`"Online"` ou `"Offline"`) |

## 6. Spécification `MySQLDatabase` (`schema.kubedb.com/v1alpha1`)

`MySQLDatabase` active la gestion déclarative multi-locataires de schémas et
d'identifiants dynamiques via KubeDB Schema Manager (`kubedb-schema-manager`)
et KubeVault.

| Champ | Type | Requis | Description |
| :--- | :--- | :--- | :--- |
| `spec.database.serverRef.name` / `.namespace` | `string` | Oui | Instance `MySQL` cible hébergeant le schéma |
| `spec.database.config.name` | `string` | Oui | Nom du schéma SQL à créer sur le serveur |
| `spec.database.config.characterSet` | `string` | Non | Jeu de caractères SQL initial (par exemple `utf8mb4` ou `big5`) |
| `spec.database.config.encryption` | `string` | Non | Chiffrement au repos du schéma (`enable` ou `disable`) |
| `spec.database.config.readOnly` | `int` | Non | Mode lecture seule (`0` ou `1`) |
| `spec.vaultRef.name` / `.namespace` | `string` | Oui | Serveur KubeVault gérant les comptes SQL temporaires |
| `spec.accessPolicy.subjects[]` | `[]Subject` | Oui | Comptes autorisés (`kind`, `name`, `namespace`) à récupérer des identifiants |
| `spec.accessPolicy.defaultTTL` | `Duration` | Oui | Durée de validité par défaut des identifiants générés (par exemple `"10m"`) |
| `spec.init.initialized` | `bool` | Non | Indique si l'initialisation a déjà eu lieu (`false` à la création) |
| `spec.init.script.scriptPath` | `string` | Non | Répertoire de montage du fichier `.sql` dans le conteneur d'initialisation |
| `spec.init.script.configMap` / `.secret` | `VolumeSource` | Non | Source `ConfigMap` ou `Secret` contenant le script `.sql` |
| `spec.init.snapshot.repository` | `ObjectRef` | Non | Ressource `Repository` (`name`, `namespace`) contenant l'instantané |
| `spec.init.snapshot.snapshotId` | `string` | Non | Identifiant précis de l'instantané à restaurer |
| `spec.deletionPolicy` | `string` | Oui | Politique de suppression du schéma et des objets associés (`Delete`, `Halt`, `WipeOut`, `DoNotTerminate`) |

Schéma YAML valide `MySQLDatabase` (`schema.kubedb.com/v1alpha1`) :

```yaml
# Valid MySQLDatabase CR using KubeDB Schema Manager and KubeVault accessPolicy.
apiVersion: schema.kubedb.com/v1alpha1
kind: MySQLDatabase
metadata:
  name: app-schema
  namespace: demo
spec:
  database:
    serverRef:
      name: mysql-prod
      namespace: demo
    config:
      name: appdb
      characterSet: utf8mb4
      encryption: disable
      readOnly: 0
  vaultRef:
    name: vault
    namespace: kubevault
  accessPolicy:
    subjects:
      - kind: ServiceAccount
        name: "app-reader"
        namespace: "demo"
    defaultTTL: "10m"
  init:
    initialized: false
    script:
      scriptPath: "etc/config"
      configMap:
        name: schema-init-sql
  deletionPolicy: "Delete"
```

## 7. Spécification `MySQLMigration` (`courier.kubedb.com/v1alpha1`)

Déclare une migration en ligne depuis une source MySQL externe ou RDS vers une
cible KubeDB via `kubedb-courier`. Le pipeline couvre schéma, instantané
parallèle et flux CDC.

| Champ | Type | Défaut | Description |
| :--- | :--- | :--- | :--- |
| `spec.source.connectionInfo.appBinding` | `ObjectRef` | — | Référence recommandée (`name`, `namespace`) vers un `AppBinding` source (mutuellement exclusif avec `url`) |
| `spec.source.connectionInfo.url` | `string` | — | Chaîne de connexion directe (par exemple `mysql://user:pass@host:3306/`) |
| `spec.source.connectionInfo.dbName` | `string` | `"mysql"` | Base interne utilisée comme point d'entrée de connexion |
| `spec.source.connectionInfo.maxConnections` | `int` | `100` | Nombre maximal de connexions simultanées vers l'instance |
| `spec.source.connectionInfo.tls` | `object` | — | Chemins PEM (`caFile`, `certFile`, `keyFile`), `insecureSkipVerify`, `serverName` |
| `spec.source.schema.enabled` | `bool` | — | Active la recréation du schéma sur la cible avant la copie des données |
| `spec.source.schema.database` | `[]string` | `[]` | Bases à inclure (`[]` inclut toutes les bases sauf `mysql`, `information_schema`, `performance_schema`, `sys`) |
| `spec.source.schema.excludeDatabase` | `[]string` | `[]` | Bases à exclure de la migration |
| `spec.source.snapshot.enabled` | `bool` | — | Active la copie initiale des lignes existantes |
| `spec.source.snapshot.pipeline.workers` | `int` | `3` | Travailleurs parallèles lisant chacun une table distincte |
| `spec.source.snapshot.pipeline.sinkers` | `int` | `3` | Travailleurs d'écriture parallèles vers la cible par travailleur lecteur |
| `spec.source.snapshot.pipeline.buffer` | `int` | `10` | Taille en mémoire de la file (en enregistrements) entre lecteurs et écrivains |
| `spec.source.snapshot.pipeline.read_batch_size` | `int` | `5000` | Nombre de lignes lues par lot sur la source |
| `spec.source.snapshot.pipeline.write_batch_size` | `int` | `500` | Nombre de lignes écrites par lot sur la cible |
| `spec.source.streaming.enabled` | `bool` | — | Active la réplication continue CDC après l'instantané jusqu'à la bascule |
| `spec.target.connectionInfo` | `object` | — | Mêmes champs `connectionInfo` que la source (`appBinding` créé par KubeDB) |
| `spec.jobDefaults.imagePullPolicy` | `string` | `IfNotPresent` | Politique de téléchargement d'image du Job de migration |
| `spec.jobDefaults.backoffLimit` | `int32` | `6` | Nombre de tentatives avant marquage en échec |
| `spec.jobDefaults.ttlSecondsAfterFinished` | `int32` | — | Délai en secondes avant nettoyage automatique d'un Job terminé |
| `spec.jobDefaults.activeDeadlineSeconds` | `int64` | — | Durée maximale d'activité du Job en secondes |
| `spec.jobTemplate` | `PodTemplateSpec` | — | Paramètres pod du Job (`securityContext`, `nodeSelector`, `resources`, `serviceAccountName`) |
| `status.phase` | `string` | — | `Pending`, `Running`, `Succeeded` ou `Failed` |
| `status.progress` | `object` | — | `dbType` et `info` (`Stage`, `Lag`, `Progress` affichés par `kubectl get mysqlmigrations`) |
| `status.conditions[]` | `[]Condition` | — | Conditions `MigratorJobTriggered`, `MigrationRunning`, `MigrationSucceeded`, `MigrationFailed` |

## 8. Tableau de parité CRD MySQL contre MariaDB

| Domaine CRD | MySQL (`kubedb/mysql v0.62.0`) | MariaDB (`kubedb/mariadb v0.53.0`) | Différences notables |
| :--- | :--- | :--- | :--- |
| Ressource principale | `MySQL` (`kubedb.com/v1`) | `MariaDB` (`kubedb.com/v1`) | MySQL : `GroupReplication`, `InnoDBCluster`, `SemiSynchronous`, `allowedSchemas`. MariaDB : `GaleraCluster`, `MariaDBReplication` (MaxScale), `spec.distributed: true` |
| Catalogue versions | `MySQLVersion` (`catalog.kubedb.com/v1alpha1`) | `MariaDBVersion` (`catalog.kubedb.com/v1alpha1`) | MySQL : `replicationModeDetector.image`, `databasePolicyName: mysql-db`, `updateConstraints.{allowlist,denylist}.{groupReplication,standalone}`. MariaDB : `maxscale`, `archiver.addon`, `databasePolicyName: maria-db` |
| Liaison applicative | `AppBinding` (`type: kubedb.com/mysql`) | `AppBinding` (`type: kubedb.com/mariadb`) | Structure identique (sans `status`, clés Secret `username` et `password`) |
| Opérations Jour-2 | `MySQLOpsRequest` (`ops.kubedb.com/v1alpha1`) | `MariaDBOpsRequest` (`ops.kubedb.com/v1alpha1`) | Mêmes types d'opérations et mode `verticalScaling.mode: InPlace`. MariaDB ajoute `verticalScaling.coordinator` et dégrade `InPlace` vers `Restart` si `distributed: true` |
| Autoscaling | `MySQLAutoscaler` (`autoscaling.kubedb.com/v1alpha1`) | `MariaDBAutoscaler` (`autoscaling.kubedb.com/v1alpha1`) | Structure identique sous `spec.compute.<moteur>` et `spec.storage.<moteur>` |
| Gestion de schémas | `MySQLDatabase` (`schema.kubedb.com/v1alpha1`) | Absent | Spécifique à MySQL (`kubedb-schema-manager` + KubeVault) |
| Migration CDC | `MySQLMigration` (`courier.kubedb.com/v1alpha1`) | `MariaDBMigration` (`courier.kubedb.com/v1alpha1`) | Schéma et valeurs par défaut pipeline identiques (`workers: 3`, `sinkers: 3`, `buffer: 10`, `read_batch_size: 5000`, `write_batch_size: 500`) |

## Sections associées

| Thème | Page |
| :--- | :--- |
| Spécification détaillée MariaDB et AppBinding | [Référence des CRD MariaDB, MariaDBVersion et AppBinding](specification-mariadb-et-appbinding.md) |
| Spécification OpsRequest et Autoscaler MariaDB | [Spécification MariaDBOpsRequest et MariaDBAutoscaler](specification-opsrequest-et-autoscaler.md) |
| Comparaison architecturale des pipelines MySQL et MariaDB | [Cycle de vie de l'opérateur MySQL et parité MariaDB](../../04-explications/vue-architecture/cycle-de-vie-operateur-mysql-et-parite-mariadb.md) |
