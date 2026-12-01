# Spécification de la CRD Branch (courier.kubedb.com/v1alpha1)

Référence complète de la ressource `Branch` de KubeDB Courier (`v2026.11.15`)
pour le clonage copy-on-write de bases MariaDB sur stockage CSI Ceph RBD.

## 1. Spécification principale (`Branch.spec`)

La ressource `Branch` est portée par un espace de noms et créée sur le cluster
source (dans l'espace de noms de la base source).

### Section `spec.source`

| Champ | Type | Requis | Défaut | Description |
| :--- | :--- | :--- | :--- | :--- |
| `spec.source.databaseRef.apiGroup` | `string` | Oui | — | Groupe API de la base source (`kubedb.com`). |
| `spec.source.databaseRef.kind` | `string` | Oui | — | Type de ressource source (`MariaDB`). |
| `spec.source.databaseRef.name` | `string` | Oui | — | Nom de la base `MariaDB` source (`Ready` et `Durable` sur Ceph RBD). |
| `spec.source.namespace` | `string` | Non | Espace de noms de `Branch` | Espace de noms de la base source. |

### Section `spec.target`

| Champ | Type | Requis | Défaut | Description |
| :--- | :--- | :--- | :--- | :--- |
| `spec.target.name` | `string` | Oui | — | Nom unique de la base `MariaDB` créée dans l'espace de noms cible. |
| `spec.target.namespace` | `string` | Oui | — | Espace de noms cible accueillant la branche. |
| `spec.target.clusterName` | `string` | Non | *(omis : mode Local)* | Nom OCM `ManagedCluster` du cluster cible pour le branchement multi-cluster. |
| `spec.target.storageClassName` | `string` | Oui | — | `StorageClass` cible compatible CSI/Ceph RBD (par exemple `ceph-rbd`). |
| `spec.target.resources` | `ResourceRequirements` | Non | — | Requêtes et limites CPU/mémoire du conteneur MariaDB cible (ne redimensionne pas le stockage). |
| `spec.target.issuerRef` | `ObjectRef` | Si source TLS | — | `Issuer` ou `ClusterIssuer` cert-manager (`apiGroup: cert-manager.io`) sur le cluster cible. |

### Paramètres d'instantané, suppression et sécurité

| Champ | Type | Requis | Défaut | Description |
| :--- | :--- | :--- | :--- | :--- |
| `spec.volumeSnapshotClassName` | `string` | Non | Classe par défaut | Nom explicite de `VolumeSnapshotClass` (par exemple `ceph-rbd-snapclass`), requis sur les deux clusters en multi-cluster. |
| `spec.deletionPolicy` | `string` | Non | `Delete` | `Delete` (supprime cible, PVC, secrets, Jobs et instantanés) ou `Orphan` (conserve la base, les PVC et les secrets). |
| `spec.resetRootPassword` | `bool` | Non | `false` | Déclenche une `MariaDBOpsRequest` `RotateAuth` (`<branch>-branch-reset-<gen>`) avant l'état `Ready`. |

## 2. Rafraîchissement planifié (`spec.schedule` et `spec.historyLimit`)

Un rafraîchissement remplace les volumes cibles par un nouvel instantané source
et réexécute `resetRootPassword` ainsi que `postActions`. Les écritures propres
à la branche sont effacées.

| Champ | Type | Défaut | Description |
| :--- | :--- | :--- | :--- |
| `spec.schedule.cron` | `string` | — | Expression cron standard évaluée dans le fuseau du contrôleur Courier (par exemple `"*/10 * * * *"`). |
| `spec.historyLimit.success` | `int32` | — | Nombre d'exécutions réussies conservées dans `status.history` (par exemple `3`). |
| `spec.historyLimit.failed` | `int32` | — | Nombre d'exécutions échouées conservées dans `status.history` (par exemple `2`). |

## 3. Post-actions séquentielles (`spec.postActions[]`)

Courier exécute chaque entrée de `spec.postActions[]` dans l'ordre sous forme de
Job Kubernetes distinct dans l'espace de noms cible (conteneur nommé `actions`).

| Champ | Type | Défaut | Description |
| :--- | :--- | :--- | :--- |
| `spec.postActions[].image` | `string` | Requis | Image conteneur exécutant les commandes (par exemple `ghcr.io/appscode-images/mariadb:12.3.2-noble`). |
| `spec.postActions[].jobDefaults.imagePullPolicy` | `string` | `IfNotPresent` | Politique de téléchargement de l'image du Job. |
| `spec.postActions[].jobDefaults.backoffLimit` | `int32` | `3` | Nombre maximal de tentatives en cas d'échec. |
| `spec.postActions[].jobDefaults.activeDeadlineSeconds` | `int64` | `900` | Délai maximal d'exécution du Job en secondes. |
| `spec.postActions[].jobDefaults.ttlSecondsAfterFinished` | `int32` | `3600` | Durée de conservation en secondes après fin du Job. |
| `spec.postActions[].jobTemplate.metadata` | `ObjectMeta` | — | Labels et annotations personnalisés appliqués au pod du Job. |
| `spec.postActions[].jobTemplate.spec.args` | `[]string` | — | Arguments conteneur (supporte l'expansion Kubernetes `$(MYSQL_USER)`). |
| `spec.postActions[].jobTemplate.spec.resources` | `ResourceRequirements` | — | Requêtes et limites CPU/mémoire du conteneur `actions`. |

### Variables d'environnement injectées dans le conteneur `actions`

| Variable | Valeur ou source | Usage |
| :--- | :--- | :--- |
| `MYSQL_HOST` | Nom du Service cible (`<target-name>`) | Hôte SQL dans l'espace de noms cible. |
| `MYSQL_TCP_PORT` | `3306` | Port TCP MariaDB. |
| `MYSQL_USER` | Clé `username` du Secret auth cible | Utilisateur transmis via `--user=$(MYSQL_USER)`. |
| `MYSQL_PWD` | Clé `password` du Secret auth cible | Mot de passe courant injecté par référence Secret. |

Labels appliqués aux Jobs d'action :
`courier.kubedb.com/branch=<branch-name>` et
`courier.kubedb.com/branch-namespace=<source-namespace>`.

## 4. Modes d'exécution et champs `Branch.status`

| Mode (`status.mode`) | Contexte d'exécution | Ressources associées |
| :--- | :--- | :--- |
| `Local` | Même cluster (`spec.target.clusterName` omis) | `Branch` unique dans l'espace de noms source, instantané importé dans l'espace cible. |
| `Initiator` | Cluster source en multi-cluster OCM | Crée `BranchWork` sur le hub (`namespace: <source-cluster>`), pilote le planning. |
| `Creator` | Cluster cible en multi-cluster OCM | Reçoit la livraison via `ManifestWork` (`namespace: <target-cluster>`), provisionne la base cible. |

| Champ `status` | Type | Description |
| :--- | :--- | :--- |
| `status.phase` | `string` | Phase globale (`Ready`, `Refreshing`, `ActionsRunning`, `Failed`). |
| `status.mode` | `string` | Mode d'exécution : `Local`, `Initiator` ou `Creator`. |
| `status.conditions[]` | `[]Condition` | Conditions : `SnapshotReady`, `TargetCreated`, `TargetReady`, `RootPasswordReset`, `PostActionsCompleted`, `Ready`. |
| `status.resources` | `object` | Références gérées : `authSecret`, `clonedPVCs`, `postActionJob`. |
| `status.refreshGeneration` | `int64` | Génération courante (`0` omis à la copie initiale, incrémentée à chaque rafraîchissement). |
| `status.lastRefreshTime` | `Timestamp` | Horodatage de la dernière exécution de rafraîchissement. |
| `status.lastSuccessfulRefreshTime` | `Timestamp` | Base de calcul de la colonne `FRESHNESS` de `kubectl get branch`. |
| `status.nextRefreshTime` | `Timestamp` | Prochaine échéance planifiée par `spec.schedule.cron`. |
| `status.history[]` | `[]object` | Historique des exécutions (`at`, `result`). |
| `status.snapshot` | `object` | État des instantanés (`generation`, `ready`, `strategy`, `members[].creationTime`). |

## Sections associées

| Thème | Page |
| :--- | :--- |
| Créer et rafraîchir une branche | [Créer et rafraîchir des branches MariaDB](../../02-guides-pratiques/exploitation/creer-et-rafraichir-branches-mariadb.md) |
| Isoler les secrets et anonymiser les PII | [Réinitialiser le mot de passe et exécuter les post-actions](../../02-guides-pratiques/securite/isoler-identifiants-branche-et-post-actions.md) |
| Comprendre l'architecture de branchement | [Architecture sauvegarde, PITR et branchement](../../04-explications/vue-architecture/architecture-sauvegarde-pitr-branching.md) |
