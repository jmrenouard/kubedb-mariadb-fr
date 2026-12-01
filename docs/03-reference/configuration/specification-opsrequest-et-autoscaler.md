# Référence des CRD MariaDBOpsRequest, MariaDBAutoscaler et Migration

Spécification des champs pour les opérations Jour-2 (`MariaDBOpsRequest`),
l'autoscaling (`MariaDBAutoscaler`), les migrations (`MariaDBMigration`) et les
recommandations (`Recommendation`).

## 1. Spécification `MariaDBOpsRequest` (`ops.kubedb.com/v1alpha1`)

Une ressource `MariaDBOpsRequest` exécute une seule opération à la fois sur la
base référencée par `spec.databaseRef.name`.

### Types d'opérations (`spec.type`)

| Type (`spec.type`) | Section `spec` associée | Rôle |
| :--- | :--- | :--- |
| `UpdateVersion` (`Upgrade`) | `spec.updateVersion` | Met à jour vers une version `MariaDBVersion` supérieure (aucun retour arrière direct). |
| `HorizontalScaling` | `spec.horizontalScaling` | Ajuste le nombre de nœuds MariaDB ou MaxScale. |
| `VerticalScaling` | `spec.verticalScaling` | Modifie les requêtes et limites CPU/mémoire des conteneurs. |
| `VolumeExpansion` | `spec.volumeExpansion` | Étend la capacité des PVC MariaDB ou MaxScale. |
| `Reconfigure` | `spec.configuration` | Remplace, fusionne ou supprime la configuration `my.cnf`. |
| `ReconfigureTLS` | `spec.tls` | Active, renouvelle, modifie ou supprime les certificats TLS. |
| `RotateAuth` | `spec.authentication` | Renouvelle le mot de passe `root` (généré ou fourni). |
| `Restart` | *(aucune section dédiée)* | Exécute un redémarrage progressif des pods du cluster. |

### Paramètres détaillés de `MariaDBOpsRequest.spec`

| Champ | Type | Défaut / Valeurs | Description |
| :--- | :--- | :--- | :--- |
| `spec.databaseRef.name` | `string` | Requis | Nom de l'objet `MariaDB` cible dans le même espace de noms. |
| `spec.apply` | `string` | `IfReady` | Politique d'exécution (`IfReady` ou `Always`). |
| `spec.timeout` | `Duration` | — | Délai maximal d'exécution de l'opération (par exemple `5m`). |
| `spec.updateVersion.targetVersion` | `string` | — | Nom de la `MariaDBVersion` cible (par exemple `"12.3.2"`). |
| `spec.horizontalScaling.member` | `int32` | — | Nombre cible de réplicas après mise à l'échelle. |
| `spec.horizontalScaling.maxscale` | `bool` | `false` | Cible le `PetSet` MaxScale si `true`, MariaDB si `false`. |
| `spec.verticalScaling.mariadb.resources` | `ResourceRequirements` | — | Requêtes et limites (`requests`, `limits`) du conteneur `mariadb`. |
| `spec.verticalScaling.maxscale.resources` | `ResourceRequirements` | — | Requêtes et limites du conteneur `maxscale`. |
| `spec.verticalScaling.exporter.resources` | `ResourceRequirements` | — | Requêtes et limites du conteneur `exporter`. |
| `spec.verticalScaling.coordinator.resources` | `ResourceRequirements` | — | Requêtes et limites du conteneur `md-coordinator`. |
| `spec.verticalScaling.mode` | `string` | `Restart` | `Restart` (redémarrage des pods) ou `InPlace` (`pods/resize` sans redémarrage, repli automatique sur `Restart` si le nœud manque de capacité ou en mode distribué). |
| `spec.volumeExpansion.mariadb` | `Quantity` | — | Capacité cible des PVC MariaDB (par exemple `"2Gi"`). |
| `spec.volumeExpansion.maxscale` | `Quantity` | — | Capacité cible des PVC MaxScale (par exemple `"100Mi"`). |
| `spec.volumeExpansion.mode` | `string` | `Online` | `Online` ou `Offline` selon la `StorageClass` (`allowVolumeExpansion: true` requis). |
| `spec.configuration.configSecret.name` | `string` | — | Secret de remplacement complet pour la configuration `.cnf`. |
| `spec.configuration.applyConfig` | `map[string]string` | — | Fichiers `.cnf` fusionnés dans le Secret de configuration existant ou créé. |
| `spec.configuration.removeCustomConfig` | `bool` | `false` | Supprime toute configuration personnalisée (exige un redémarrage). |
| `spec.configuration.restart` | `string` | `auto` | `auto` (l'opérateur décide), `"false"` (dynamique sans redémarrage), `"true"` (redémarrage forcé). |
| `spec.tls.issuerRef` | `ObjectRef` | — | Nouvel `Issuer` ou `ClusterIssuer` cert-manager. |
| `spec.tls.certificates[]` | `[]object` | — | Liste des certificats TLS à créer ou modifier. |
| `spec.tls.requireSSL` | `bool` | — | Active ou désactive `requireSSL` sur la base. |
| `spec.tls.rotateCertificates` | `bool` | `false` | Force la rotation des certificats TLS existants. |
| `spec.tls.remove` | `bool` | `false` | Supprime la configuration TLS de l'instance. |
| `spec.authentication.secretRef` | `ObjectRef` | — | Secret `kubernetes.io/basic-auth` fourni par l'utilisateur (`RotateAuth`). Omis pour génération automatique. Conserve `username.prev` et `password.prev`. |

**ATTENTION :** `spec.configuration.removeCustomConfig: true` nécessite un
redémarrage. Utilisez `restart: auto` ou `restart: "true"`. La valeur
`restart: "false"` fait échouer la `MariaDBOpsRequest`.

## 2. Spécification `MariaDBAutoscaler` (`autoscaling.kubedb.com/v1alpha1`)

L'autoscaling stockage `v2026.11.15` lit l'usage PVC depuis le serveur de
métriques intégré (`--set kubedb-autoscaler.storage-metrics-server.enabled=true`
exposant `custom.metrics.k8s.io`), sans Prometheus ni Metrics Server externes.

| Champ | Type | Valeurs / Défaut | Description |
| :--- | :--- | :--- | :--- |
| `spec.databaseRef.name` | `string` | Requis | Nom de l'objet `MariaDB` surveillé. |
| `spec.compute.mariadb.trigger` | `string` | `"On"` \| `"Off"` | Active ou désactive l'autoscaling calcul. |
| `spec.compute.mariadb.minAllowed` | `ResourceList` | Aucun minimum | Plancher CPU et mémoire recommandé (`cpu`, `memory`). |
| `spec.compute.mariadb.maxAllowed` | `ResourceList` | Aucun maximum | Plafond CPU et mémoire recommandé (`cpu`, `memory`). |
| `spec.compute.mariadb.controlledResources` | `[]string` | `["cpu", "memory"]` | Ressources pilotées par l'autoscaler. |
| `spec.compute.mariadb.containerControlledValues` | `string` | `RequestsAndLimits` \| `RequestsOnly` | Portée d'ajustement des ressources conteneur. |
| `spec.compute.mariadb.resourceDiffPercentage` | `int32` | — | Écart minimal (%) entre valeur actuelle et recommandation pour déclencher le scaling. |
| `spec.compute.mariadb.podLifeTimeThreshold` | `Duration` | — | Âge minimal d'au moins un pod avant déclenchement (par exemple `5m`). |
| `spec.storage.mariadb.trigger` | `string` | `"On"` \| `"Off"` | Active ou désactive l'autoscaling stockage. |
| `spec.storage.mariadb.usageThreshold` | `int32` | `%` | Seuil d'occupation disque (%) déclenchant l'extension. |
| `spec.storage.mariadb.scalingThreshold` | `int32` | `%` | Pourcentage d'augmentation de capacité appliqué au volume actuel. |
| `spec.storage.mariadb.expansionMode` | `string` | `Online` \| `Offline` (défaut `Online`) | Mode transmis à la `MariaDBOpsRequest` `VolumeExpansion`. |

## 3. Spécification `MariaDBMigration` (`courier.kubedb.com/v1alpha1`)

| Champ | Type | Défaut | Description |
| :--- | :--- | :--- | :--- |
| `spec.source.connectionInfo.appBinding` | `ObjectRef` | — | Référence `AppBinding` source (`name`, `namespace`). Exclusif avec `url`. |
| `spec.source.connectionInfo.url` | `string` | — | Chaîne de connexion directe (`mysql://user:pass@host:3306/`). |
| `spec.source.connectionInfo.dbName` | `string` | `"mysql"` | Base initiale utilisée à la connexion. |
| `spec.source.connectionInfo.maxConnections` | `int32` | — | Plafond de connexions simultanées ouvertes sur la source. |
| `spec.source.connectionInfo.tls` | `object` | — | Chemins PEM (`caFile`, `certFile`, `keyFile`, `insecureSkipVerify`, `serverName`). |
| `spec.source.schema.enabled` | `bool` | — | Active la recréation des schémas et tables avant copie. |
| `spec.source.schema.database` / `excludeDatabase` | `[]string` | `[]` | Listes d'inclusion et d'exclusion (les bases système sont exclues si vide). |
| `spec.source.snapshot.enabled` | `bool` | — | Active la copie initiale des lignes existantes. |
| `spec.source.snapshot.pipeline.workers` | `int32` | `3` | Travailleurs parallèles de lecture (1 table par travailleur). |
| `spec.source.snapshot.pipeline.sinkers` | `int32` | `3` | Écrivains parallèles par travailleur vers la cible. |
| `spec.source.snapshot.pipeline.buffer` | `int32` | `10` | Taille en enregistrements de la file mémoire lecteur-écrivain. |
| `spec.source.snapshot.pipeline.read_batch_size` | `int32` | `5000` | Nombre de lignes lues par lot sur la source. |
| `spec.source.snapshot.pipeline.write_batch_size` | `int32` | `500` | Nombre de lignes écrites par lot sur la cible. |
| `spec.source.streaming.enabled` | `bool` | — | Active la capture continue CDC après l'instantané initial. |
| `spec.target.connectionInfo` | `object` | Requis | Connexion vers la cible KubeDB (`appBinding` ou `url`, `dbName`, `maxConnections`, `tls`). |
| `spec.jobDefaults` | `object` | `IfNotPresent`, `backoffLimit: 6` | Paramètres par défaut du Job (`imagePullPolicy`, `backoffLimit`, `ttlSecondsAfterFinished`, `activeDeadlineSeconds`). |
| `spec.jobTemplate` | `PodTemplateSpec` | — | Paramètres runtime du pod de migration (`securityContext`, `nodeSelector`, `resources`, `serviceAccountName`). |

Phases de statut `MariaDBMigration` : `Pending`, `Running`, `Succeeded`,
`Failed`. Les colonnes de `status.progress.info` exposent `Stage`, `Lag` et
`Progress`.

## 4. Types de `Recommendation` pour MariaDB

Les recommandations sont générées par KubeDB Ops-Manager et exécutées par
KubeDB Supervisor après approbation (`status.approvalStatus: Approved` ou
`ApprovalPolicy` + `MaintenanceWindow`).

| Type de recommandation | Champ déclencheur MariaDB | Seuil de génération | OpsRequest générée |
| :--- | :--- | :--- | :--- |
| `VersionUpdate` | `spec.version` | Nouvelle version patch, mineure ou majeure disponible | `UpdateVersion` |
| `SameVersionUpdate` | `spec.version` | Image conteneur reconstruite (correctif sécurité) pour la même version | `UpdateVersion` |
| `RotateTLS` | `spec.tls.certificates[].duration` | `< 1 mois` restant (si durée `> 1 mois`) ou `1/3` restant (si `<= 1 mois`) | `ReconfigureTLS` |
| `RotateAuth` | `spec.authSecret.rotateAfter` | `< 1 mois` restant (si durée `> 1 mois`) ou `1/3` restant (si `<= 1 mois`) | `RotateAuth` |

## Sections associées

| Thème | Page |
| :--- | :--- |
| Reconfigurer les paramètres MariaDB | [Reconfigurer les paramètres MariaDB](../../02-guides-pratiques/exploitation/reconfigurer-parametres-mariadb.md) |
| Activer l'autoscaling stockage intégré | [Configurer l'autoscaling stockage](../../02-guides-pratiques/exploitation/configurer-autoscaling-stockage.md) |
| Comprendre la réconciliation OpsRequest | [Réconciliation des OpsRequest Jour-2](../../04-explications/analyses-internes/reconciliation-day2-opsrequest.md) |
