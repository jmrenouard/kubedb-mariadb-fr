# Référence de configuration de sauvegarde, restauration et PITR

Spécifications des champs KubeStash (`core.kubestash.com/v1alpha1`,
`storage.kubestash.com/v1alpha1`), Stash (`stash.appscode.com/v1beta1`) et
`MariaDBArchiver` (`archiver.kubedb.com/v1alpha1`) pour MariaDB `12.3.2`.

## 1. KubeStash : `BackupStorage` et `RetentionPolicy`

### `BackupStorage` (`storage.kubestash.com/v1alpha1`)

| Champ | Type | Valeurs / Exemples | Description |
| :--- | :--- | :--- | :--- |
| `spec.storage.provider` | `string` | `s3`, `gcs`, `local` | Fournisseur de stockage cible. |
| `spec.storage.s3` | `object` | `bucket`, `endpoint`, `region`, `prefix`, `secretName` | Backend S3 / MinIO / Linode Object Storage. |
| `spec.storage.gcs` | `object` | `bucket`, `prefix`, `secretName` | Backend Google Cloud Storage (`GOOGLE_PROJECT_ID`, `GOOGLE_SERVICE_ACCOUNT_JSON_KEY`). |
| `spec.storage.local` | `object` | `mountPath`, `persistentVolumeClaim.claimName` | Backend PVC local ou NFS CSI (`nfs.csi.k8s.io`). |
| `spec.usagePolicy.allowedNamespaces.from` | `string` | `All`, `Same`, `Selector` | Portée d'utilisation du stockage par d'autres espaces de noms. |
| `spec.default` | `bool` | `true` \| `false` | Désigne le stockage par défaut. |
| `spec.deletionPolicy` | `string` | `Delete` \| `WipeOut` | Politique de nettoyage du backend lors de sa suppression. |
| `spec.runtimeSettings.pod.securityContext` | `PodSecurityContext` | `fsGroup: 999`, `runAsUser: 999` | Contexte de sécurité requis pour les volumes NFS locaux. |

### `RetentionPolicy` (`storage.kubestash.com/v1alpha1`)

Les compteurs de rétention utilisent des dictionnaires imbriqués `{last: N}`.

| Champ | Type | Exemple | Description |
| :--- | :--- | :--- | :--- |
| `spec.default` | `bool` | `true` | Politique de rétention par défaut dans l'espace de noms. |
| `spec.maxRetentionPeriod` | `string` | `"30d"`, `"2mo"` | Durée maximale de conservation des instantanés. |
| `spec.successfulSnapshots.last` | `int32` | `5` ou `100` | Nombre de derniers instantanés réussis conservés. |
| `spec.failedSnapshots.last` | `int32` | `2` | Nombre de derniers instantanés en échec conservés. |
| `spec.usagePolicy.allowedNamespaces.from` | `string` | `All` | Espaces de noms autorisés à référencer cette politique. |

## 2. KubeStash : `BackupConfiguration` et `RestoreSession`

KubeStash utilise l'addon `mariadb-addon` (`mariadb-dump`) et chiffre les
sauvegardes avec un secret contenant la clé `RESTIC_PASSWORD`.

| Ressource et champ | Type | Valeurs / Exemples | Description |
| :--- | :--- | :--- | :--- |
| `BackupConfiguration.spec.target` | `TypedObjectRef` | `apiGroup: kubedb.com`, `kind: MariaDB`, `name`, `namespace` | Base MariaDB ciblée. |
| `BackupConfiguration.spec.backends[]` | `[]object` | `name`, `storageRef`, `retentionPolicy` | Un ou plusieurs backends (S3 et GCS simultanés pris en charge). |
| `BackupConfiguration.spec.sessions[].scheduler.schedule` | `string` | `"*/5 * * * *"` | Planification cron générant un `CronJob`. |
| `BackupConfiguration.spec.sessions[].scheduler.jobTemplate.backoffLimit` | `int32` | `1` | Limite de tentatives du Job de déclenchement. |
| `BackupConfiguration.spec.sessions[].repositories[]` | `[]object` | `name`, `backend`, `directory`, `encryptionSecret` | Dépôt Restic chiffré associé à un backend. |
| `BackupConfiguration.spec.sessions[].addon.name` | `string` | `mariadb-addon` | Addon de sauvegarde logique MariaDB. |
| `BackupConfiguration.spec.sessions[].addon.tasks[].name` | `string` | `logical-backup` | Nom de la tâche exécutée. |
| `BackupConfiguration.spec.sessions[].addon.tasks[].params.args` | `string` | `--flush-logs` ou `--databases testdb` | Arguments transmis directement à `mariadb-dump`. |
| `BackupConfiguration.spec.sessions[].addon.jobTemplate.spec` | `PodSpec` | `securityContext`, `resources` | UID/GID (`runAsUser`, `runAsGroup`) et quotas CPU/mémoire du Job. |
| `RestoreSession.spec.target` | `TypedObjectRef` | `apiGroup: kubedb.com`, `kind: MariaDB` | Base cible déployée avec `spec.init.waitForInitialRestore: true`. |
| `RestoreSession.spec.dataSource` | `object` | `repository`, `snapshot` (`latest` ou nom précis), `encryptionSecret` | Source de restauration. |
| `RestoreSession.spec.addon.tasks[].name` | `string` | `logical-backup-restore` | Tâche de restauration logique. |
| `RestoreSession.spec.addon.tasks[].params.args` | `string` | `testdb` | Filtre la restauration sur une base précise. |

Labels créés par KubeStash sur chaque `Snapshot` (`storage.kubestash.com`) :
`kubestash.com/app-ref-kind`, `kubestash.com/app-ref-name`,
`kubestash.com/app-ref-namespace` et `kubestash.com/repo-name`.

## 3. Stash hérité (`stash.appscode.com/v1beta1`)

| Champ | Type | Valeur / Exemple | Description |
| :--- | :--- | :--- | :--- |
| `spec.task.name` | `string` | `mariadb-backup-12.3.2` / `mariadb-restore-12.3.2` | Tâche versionnée de sauvegarde ou restauration Stash. |
| `spec.task.params[]` | `[]Param` | `name: args`, `value: --databases testdb` ou `--one-database testdb` | Arguments transmis à `mysqldump` ou `mysql`. |
| `spec.target.ref` | `ObjectRef` | `apiVersion: appcatalog.appscode.com/v1alpha1`, `kind: AppBinding` | Cible référencée via `AppBinding`. |
| `spec.runtimeSettings.pod.securityContext` | `PodSecurityContext` | `runAsUser: 0`, `runAsGroup: 0` | Utilisateur d'exécution du pod de sauvegarde/restauration. |
| `spec.runtimeSettings.container.resources` | `ResourceRequirements` | `requests`, `limits` CPU et mémoire | Quotas du conteneur Stash. |
| `spec.retentionPolicy` | `object` | `keepLast`, `keepDaily`, `keepWeekly`, `keepMonthly`, `keepYearly`, `prune: true` | Rétention multi-niveaux Stash. |
| `RestoreSession.spec.rules[].snapshots` | `[]string` | `[latest]` ou `[<snapshot-id>]` | Un seul instantané par restauration MariaDB. |

## 4. Archivage continu et PITR (`MariaDBArchiver`)

La CRD `archiver.kubedb.com/v1alpha1` `MariaDBArchiver` associe sauvegardes
complètes par instantané CSI (`VolumeSnapshotter`) et archivage continu des
binlogs par le pod `mariadb-sidekick`.

### Champs de `MariaDBArchiver.spec`

| Champ | Type | Valeur / Exemple | Description |
| :--- | :--- | :--- | :--- |
| `spec.pause` | `bool` | `false` | Met en pause l'archivage continu si `true`. |
| `spec.databases.namespaces` | `object` | `from: Selector`, `selector.matchLabels` | Sélectionne les espaces de noms des bases archivées. |
| `spec.databases.selector` | `LabelSelector` | `matchLabels: {archiver: "true"}` | Sélectionne les ressources `MariaDB` cibles (jamais `databaseRef`). |
| `spec.retentionPolicy` | `ObjectRef` | `name`, `namespace` | Référence `RetentionPolicy` KubeStash. |
| `spec.encryptionSecret` | `ObjectRef` | `name: encrypt-secret`, `namespace` | Secret contenant `RESTIC_PASSWORD`. |
| `spec.fullBackup.driver` | `string` | `"VolumeSnapshotter"` | Pilote de sauvegarde de volume CSI. |
| `spec.fullBackup.task.params.volumeSnapshotClassName` | `string` | `"longhorn-snapshot-vsc"` | `VolumeSnapshotClass` CSI utilisée. |
| `spec.fullBackup.scheduler` | `object` | `schedule: "*/30 * * * *"`, `successfulJobsHistoryLimit`, `failedJobsHistoryLimit` | Fréquence et historique des sauvegardes complètes. |
| `spec.fullBackup.sessionHistoryLimit` | `int32` | `2` | Nombre de sessions conservées. |
| `spec.fullBackup.jobTemplate.spec.securityContext` | `PodSecurityContext` | `fsGroup: 999`, `runAsUser: 999` | Requis pour le backend NFS (`local`). |
| `spec.manifestBackup` | `object` | `scheduler`, `sessionHistoryLimit`, `jobTemplate` | Sauvegarde planifiée des manifestes Kubernetes MariaDB. |
| `spec.backupStorage.ref` | `ObjectRef` | `name`, `namespace` | Référence vers `BackupStorage` S3 ou NFS local. |

### Champs requis sur `MariaDB` pour le PITR et la restauration

| Champ sur `MariaDB` | Usage | Valeur |
| :--- | :--- | :--- |
| `metadata.labels` | Sélection par `MariaDBArchiver` | Correspond à `spec.databases.selector` (`archiver: "true"`). |
| `spec.archiver.ref` | Liaison à l'archiveur | `name` et `namespace` de `MariaDBArchiver`. |
| `spec.podTemplate.spec.containers[mariadb].args` | Activation binlog et GTID | `"--log-bin"`, `"--log-slave-updates"`, `"--wsrep-gtid-mode=ON"`. |
| `spec.init.archiver.encryptionSecret` | Déchiffrement PITR | `name` et `namespace` du secret Restic. |
| `spec.init.archiver.fullDBRepository` | Dépôt de base PITR | `name` (par exemple `mariadb-full`) et `namespace`. |
| `spec.init.archiver.recoveryTimestamp` | Horodatage cible UTC | Chaîne RFC 3339 (par exemple `"2024-09-17T05:28:26Z"`). |

Backend NFS PITR : pilote `csi-driver-nfs` `v4.5.0` installé avec
`--set feature.enableFSGroupPolicy=true` et `StorageClass` `provisioner:
nfs.csi.k8s.io`.

## Sections associées

| Thème | Page |
| :--- | :--- |
| Sauvegarder et restaurer avec KubeStash | [Sauvegarder et restaurer avec KubeStash](../../02-guides-pratiques/exploitation/sauvegarder-et-restaurer-kubestash.md) |
| Sauvegarder et restaurer avec Stash | [Sauvegarder et restaurer avec Stash](../../02-guides-pratiques/exploitation/sauvegarder-et-restaurer-stash.md) |
| Déployer l'archivage continu et le PITR | [Configurer l'archivage continu et le PITR](../../02-guides-pratiques/exploitation/configurer-pitr-s3-et-nfs.md) |
| Comparer KubeStash, Stash et PITR | [ADR-002 KubeStash, Stash et PITR](../../04-explications/decisions-architecture/adr-002-kubestash-stash-pitr-branching.md) |
