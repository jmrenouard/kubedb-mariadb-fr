# Référence des CRD MariaDB, MariaDBVersion et AppBinding

Spécification exhaustive des champs de `MariaDB` (`kubedb.com/v1`),
`MariaDBVersion` (`catalog.kubedb.com/v1alpha1`) et `AppBinding`
(`appcatalog.appscode.com/v1alpha1`).

## 1. Spécification `MariaDB` (`kubedb.com/v1`)

Pour les opérateurs KubeDB `<= v2024.6.4`, la version d'API est
`kubedb.com/v1alpha2` avec le champ `spec.terminationPolicy`.

| Champ | Type | Requis | Défaut | Description |
| :--- | :--- | :--- | :--- | :--- |
| `spec.version` | `string` | Oui | — | Nom de la ressource `MariaDBVersion` (par exemple `"12.3.2"` ou `"11.8.5"`). |
| `spec.replicas` | `int32` | Non | `1` | Nombre de pods MariaDB (`3` recommandé pour Galera ou MaxScale). |
| `spec.distributed` | `bool` | Non | `false` | Active le déploiement Galera distribué multi-cluster OCM (`true`). |
| `spec.topology.mode` | `string` | Non | — | Mode cluster mono-cluster : `GaleraCluster` ou `MariaDBReplication`. |
| `spec.topology.maxscale.replicas` | `int32` | Non | `1` | Nombre de pods proxy MaxScale (`MariaDBReplication`). |
| `spec.topology.maxscale.enableUI` | `bool` | Non | `false` | Active la console web et l'API REST MaxScale sur le port `8989`. |
| `spec.topology.maxscale.storageType` | `string` | Non | `Durable` | Type de stockage MaxScale (`Durable` ou `Ephemeral`). |
| `spec.topology.maxscale.storage` | `PVC Spec` | Non | — | Spécification PVC pour chaque pod MaxScale (`50Mi` typique). |
| `spec.storageType` | `string` | Non | `Durable` | `Durable` (PVC via `PetSet`) ou `Ephemeral` (`emptyDir`). |
| `spec.storage.storageClassName` | `string` | Si `Durable` | Classe défaut | Nom de la `StorageClass` Kubernetes. |
| `spec.storage.accessModes` | `[]string` | Si `Durable` | — | Modes d'accès PVC (par exemple `ReadWriteOnce`). |
| `spec.storage.resources.requests.storage` | `Quantity` | Si `Durable` | — | Capacité demandée par PVC. Ne pas définir `limits`. |
| `spec.authSecret.name` | `string` | Non | `<name>-auth` | Secret contenant `username` (`root`) et `password`. Non modifié si fourni par l'utilisateur. |
| `spec.authSecret.rotateAfter` | `Duration` | Non | — | Délai de validité déclenchant une `Recommendation` `RotateAuth`. |
| `spec.configuration.secretName` | `string` | Non | — | Nom du Secret contenant les fichiers `.cnf` appliqués dans `/etc/mysql/conf.d`. |
| `spec.configuration.inline` | `map[string]string` | Non | — | Fichiers `.cnf` embarqués directement dans le manifeste `MariaDB`. |
| `spec.init.script` | `VolumeSource` | Non | — | Exécute par ordre alphabétique les fichiers `.sh`, `.sql` et `.sql.gz` au démarrage. |
| `spec.init.waitForInitialRestore` | `bool` | Non | `false` | Maintient l'instance en `Provisioning` jusqu'à la fin d'une `RestoreSession` KubeStash. |
| `spec.init.archiver` | `object` | Non | — | Initialise l'instance par restauration PITR (`encryptionSecret`, `fullDBRepository`, `recoveryTimestamp`). |
| `spec.archiver.ref` | `ObjectRef` | Non | — | Référence vers `MariaDBArchiver` (`name`, `namespace`). |
| `spec.requireSSL` | `bool` | Non | `false` | Rejette les connexions TCP/IP non chiffrées par TLS/SSL. |
| `spec.tls.issuerRef` | `ObjectRef` | Si TLS | — | Référence cert-manager (`apiGroup: cert-manager.io`, `kind`: `Issuer` ou `ClusterIssuer`, `name`). |
| `spec.tls.certificates[]` | `[]object` | Non | — | Alias pris en charge : `server`, `client`, `archiver`, `metrics-exporter`. |
| `spec.monitor` | `object` | Non | — | Configuration de l'exportateur Prometheus (`agent`, `prometheus.exporter`, `prometheus.serviceMonitor`). |
| `spec.healthChecker` | `object` | Non | `10s / 10s / 1` | Paramètres `periodSeconds`, `timeoutSeconds`, `failureThreshold`. |
| `spec.halted` | `bool` | Non | `false` | Supprime `PetSet` et Services tout en conservant `MariaDB`, PVC et Secrets (`deletionPolicy: Halt`). |
| `spec.deletionPolicy` | `string` | Non | `Delete` | Politique de suppression : `DoNotTerminate`, `Halt`, `Delete` ou `WipeOut`. |

### Champs de `spec.tls.certificates[]`

| Sous-champ | Type | Description |
| :--- | :--- | :--- |
| `alias` | `string` | Identifiant du certificat : `server`, `client`, `archiver` ou `metrics-exporter`. |
| `secretName` | `string` | Nom du Secret cible (défaut `<database-name>-<cert-alias>-cert`). |
| `duration` | `Duration` | Durée de validité du certificat cert-manager. |
| `renewBefore` | `Duration` | Délai de renouvellement anticipé avant expiration. |
| `dnsNames` | `[]string` | Noms DNS inscrits dans les SAN du certificat. |
| `ipAddresses` | `[]string` | Adresses IP inscrites dans les SAN. |
| `uriSANs` / `emailSANs` | `[]string` | URI ou adresses e-mail SAN supplémentaires. |
| `subject` | `object` | Nom distinctif X.509 (`organizations`, `organizationalUnits`, `countries`, `localities`, `provinces`, `streetAddresses`, `postalCodes`, `serialNumber`). |

### Champs de `spec.podTemplate` et `spec.serviceTemplates`

| Section | Champs acceptés | Contraintes |
| :--- | :--- | :--- |
| `spec.podTemplate.metadata` | `annotations`, `labels` | Appliqués aux pods MariaDB. |
| `spec.podTemplate.controller` | `annotations` | Appliqués au `PetSet` généré. |
| `spec.podTemplate.spec` | `containers`, `initContainers`, `volumes`, `podPlacementPolicy`, `imagePullSecrets`, `nodeSelector`, `serviceAccountName`, `schedulerName`, `tolerations`, `priorityClassName`, `priority`, `securityContext` | `nodeSelector` et `containers[].env` sont immuables après création. |
| `spec.podTemplate.spec.containers[]` | `name`, `args`, `env`, `resources`, `securityContext` | Variables interdites dans `env` : `MYSQL_ROOT_PASSWORD`, `MYSQL_ALLOW_EMPTY_PASSWORD`, `MYSQL_RANDOM_ROOT_PASSWORD`, `MYSQL_ONETIME_PASSWORD`. |
| `spec.serviceTemplates[]` | `alias` (`primary`), `metadata.annotations`, `spec.type`, `ports`, `clusterIP`, `externalIPs`, `loadBalancerIP`, `loadBalancerSourceRanges`, `externalTrafficPolicy`, `healthCheckNodePort`, `sessionAffinityConfig` | Personnalise les Services Kubernetes exposés par KubeDB. |

**NOTE :** Les champs `apiVersion`, `kind`, `name`, `namespace`,
`spec.authSecret`, `spec.init`, `spec.storageType`, `spec.storage`,
`spec.podTemplate.spec.nodeSelector` et `spec.podTemplate.spec.env` sont
protégés contre la modification directe par le webhook de validation.

## 2. Spécification `MariaDBVersion` (`catalog.kubedb.com/v1alpha1`)

| Champ | Type | Requis | Défaut | Description |
| :--- | :--- | :--- | :--- | :--- |
| `metadata.name` | `string` | Oui | — | Identifiant référencé par `MariaDB.spec.version`. |
| `spec.version` | `string` | Oui | — | Version MariaDB amont de l'image. |
| `spec.deprecated` | `bool` | Non | `false` | Bloque la création de nouvelles bases si `true`. |
| `spec.db.image` | `string` | Oui | — | Image conteneur du serveur MariaDB. |
| `spec.coordinator.image` | `string` | Non | — | Image du coordinateur KubeDB MariaDB. |
| `spec.exporter.image` | `string` | Non | — | Image de l'exportateur Prometheus (`mysqld-exporter`). |
| `spec.initContainer.image` | `string` | Non | — | Image du conteneur d'initialisation (`mariadb-init`). |
| `spec.maxscale.image` | `string` | Non | — | Image du proxy MariaDB MaxScale et son `securityContext`. |
| `spec.archiver.walg.image` | `string` | Non | — | Image `mariadb-archiver` utilisée pour le PITR. |
| `spec.archiver.addon` | `object` | Non | — | Tâches KubeStash associées (`logical-backup`, `logical-backup-restore`, `manifest-backup`, `manifest-restore`, `volume-snapshot`). |
| `spec.stash.addon` | `object` | Non | — | Noms des tâches Stash (`backupTask.name`, `restoreTask.name`). |
| `spec.podSecurityPolicies.databasePolicyName` | `string` | Oui | — | Politique de sécurité pod associée (`maria-db`). |
| `spec.securityContext.runAsUser` | `int64` | Non | `999` | UID système du conteneur principal. |
| `spec.updateConstraints.allowlist` | `[]string` | Non | — | Plages de versions autorisées pour `UpdateVersion`. |

## 3. Spécification `AppBinding` (`appcatalog.appscode.com/v1alpha1`)

Un objet `AppBinding` ne possède pas de section `status`. KubeDB crée un
`AppBinding` automatique pour chaque ressource `MariaDB`.

| Champ | Type | Description |
| :--- | :--- | :--- |
| `spec.type` | `string` | Format `<groupe>/<ressource>` : `kubedb.com/mariadb` ou `monitoring.appscode.com/grafana`. |
| `spec.version` | `string` | Version de la cible (`12.3.2`). |
| `spec.appRef` | `ObjectRef` | Référence vers la ressource `MariaDB` (`apiGroup`, `kind`, `name`, `namespace`). |
| `spec.secret.name` | `string` | Nom du Secret dans le même espace de noms (clés `username` et `password` pour MariaDB, ou `token` pour Grafana). |
| `spec.clientConfig.service` | `object` | Accès interne Kubernetes : `name`, `port` (`3306`), `scheme` (`tcp` ou `mysql`). |
| `spec.clientConfig.url` | `string` | URL standard `[scheme://]host:port/[path]` sans identifiants intégrés, fragments ni paramètres de requête. |
| `spec.clientConfig.caBundle` | `[]byte` (base64) | Certificat CA encodé PEM validant le certificat serveur TLS. |
| `spec.clientConfig.insecureSkipTLSVerify` | `bool` | Désactive la vérification TLS (déconseillé en production). |
| `spec.parameters` | `object` | Paramètres additionnels (configuration Galera `gcomm://`, `sstMethod`, addon Stash). |

Variables résolues depuis `spec.type` pour les blueprints :

| Variable | Exemple pour MariaDB |
| :--- | :--- |
| `TARGET_APP_GROUP` | `kubedb.com` |
| `TARGET_APP_RESOURCE` | `mariadb` |
| `TARGET_APP_TYPE` | `kubedb.com/mariadb` |

## Sections associées

| Thème | Page |
| :--- | :--- |
| Configurer `my.cnf` et `PodTemplate` | [Configurer my.cnf et PodTemplate](../../02-guides-pratiques/deploiement/configurer-my-cnf-et-pod-template.md) |
| Consulter le catalogue des versions | [Matrice des CRD et catalogue MariaDBVersion](../architecture-specs/matrice-crd-et-catalogue-versions.md) |
| Comprendre le contrôleur et le cycle de vie | [Cycle de vie de l'opérateur KubeDB MariaDB](../../04-explications/vue-architecture/cycle-de-vie-kubedb-mariadb.md) |
