# Référence CLI : kubedb-operator, kubedb-webhook-server et kubectl-dba

Spécification exhaustive des options en ligne de commande des binaires
`kubedb-operator` et `kubedb-webhook-server`, du plugin `kubectl-dba`
`v0.69.0` et des commandes `kubectl` pour MySQL et MariaDB.

## 1. Binaire `kubedb-operator`

### Options héritées (`kubedb-operator`)

| Option | Type | Défaut | Description |
| :--- | :--- | :--- | :--- |
| `--default-seccomp-profile-type` | `string` | `""` | Profil `seccomp` appliqué par défaut aux pods |
| `-h`, `--help` | `bool` | `false` | Affiche l'aide de la commande |
| `--use-kubeapiserver-fqdn-for-aks` | `bool` | `true` | Utilise le FQDN `kube-apiserver` sur AKS (contournement `Azure/AKS#522`) |

### `kubedb-operator operator [flags]`

Lance le contrôleur KubeDB Provisioner.

| Option | Type | Défaut | Description |
| :--- | :--- | :--- | :--- |
| `--burst` | `int` | `1000000` | Rafale maximale pour la limitation client API |
| `--enable-network-policy` | `bool` | `false` | Active la génération automatique des politiques réseau |
| `--health-probe-bind-address` | `string` | `:8081` | Adresse d'écoute des sondes de santé |
| `-h`, `--help` | `bool` | `false` | Affiche l'aide de `operator` |
| `--image-pull-secrets` | `strings` | `[]` | Noms des Secrets de tirage d'images privées |
| `--insecure-registries` | `strings` | `[]` | Registres privés utilisés sans vérification TLS |
| `--kubeconfig` | `string` | `""` | Chemin du fichier `kubeconfig` d'autorisation |
| `--leader-elect` | `bool` | `false` | Active l'élection de leader pour un seul gestionnaire actif |
| `--license-file` | `string` | `""` | Chemin du fichier de licence monté |
| `--master` | `string` | `""` | Adresse du serveur API Kubernetes (remplace `kubeconfig`) |
| `--max-concurrent-reconciles` | `int` | `2` | Nombre maximal de boucles de réconciliation simultanées |
| `--metrics-bind-address` | `string` | `:8080` | Adresse d'écoute du point d'accès métriques |
| `--network-policy-flavor` | `string` | `""` | API de politique réseau (`kubernetes` ou `cilium`) |
| `--qps` | `float` | `1e+06` | Débit maximal en requêtes par seconde vers le serveur API |
| `--readiness-probe-interval` | `duration` | `10s` | Intervalle entre deux contrôles de santé vers la base de données |
| `--resync-period` | `duration` | `10m0s` | Période de relistage complet des ressources surveillées |
| `--shard-config` | `string` | `""` | Configuration de partitionnement (`operator-shard-manager`) |

### `kubedb-operator version [flags]`

Affiche les informations de version du binaire (`--check string` pour valider
une contrainte de version, `--short` pour afficher uniquement le numéro de
version, `-h/--help`).

## 2. Binaire `kubedb-webhook-server`

### Options héritées (`kubedb-webhook-server`)

Options globales : `--default-seccomp-profile-type string` et `-h/--help`.

### `kubedb-webhook-server run [flags]`

Lance le serveur de webhooks d'admission KubeDB.

| Option | Type | Défaut | Description |
| :--- | :--- | :--- | :--- |
| `--burst` | `int` | `1000000` | Rafale maximale pour la limitation client API |
| `--cert-dir` | `string` | `""` | Répertoire contenant les certificats du webhook et du serveur métriques |
| `--enable-http2` | `bool` | `false` | Active HTTP/2 sur les serveurs webhook et métriques |
| `--health-probe-bind-address` | `string` | `:8081` | Adresse d'écoute des sondes de santé |
| `-h`, `--help` | `bool` | `false` | Affiche l'aide de `run` |
| `--label-key-blacklist` | `strings` | `app.kubernetes.io/name,app.kubernetes.io/version,app.kubernetes.io/instance,app.kubernetes.io/managed-by` | Clés de labels exclues de la propagation vers les ressources générées |
| `--leader-elect` | `bool` | `false` | Active l'élection de leader pour le serveur webhook |
| `--metrics-bind-address` | `string` | `""` | Adresse du serveur métriques (`:8443` HTTPS, `:8080` HTTP ou `0` désactivé) |
| `--metrics-secure` | `bool` | `true` | Sert les métriques en HTTPS (`--metrics-secure=false` bascule en HTTP) |
| `--qps` | `float` | `1e+06` | Débit maximal en requêtes par seconde vers le serveur API |

### `kubedb-webhook-server version [flags]`

Accepte les mêmes drapeaux que `kubedb-operator version` : `--check string`,
`--short` et `-h/--help`.

## 3. Plugin `kubectl-dba` (`v0.69.0`) : installation et options globales

Installation par Krew (`krew >= v0.4.0`, index `appscode` :
`https://github.com/appscode/krew-index.git`, commande
`kubectl krew install appscode/dba`) ou binaire précompilé `v0.69.0`
(`kubectl-dba-linux-amd64.tar.gz` ou `kubectl-dba-darwin-amd64.tar.gz`).

### Commandes utilitaires globales

| Commande | Syntaxe | Options spécifiques | Description |
| :--- | :--- | :--- | :--- |
| `options` | `kubectl dba options` | `-h/--help` | Affiche la liste des 22 options globales héritées par toutes les commandes |
| `completion` | `kubectl dba completion [bash\|zsh\|fish\|powershell]` | `-h/--help` | Génère le script d'autocomplétion du shell cible |
| `version` | `kubectl dba version [flags]` | `--check string`, `--short` | Affiche la version du plugin (`v0.69.0`) ou contrôle une contrainte |

### Options héritées par toutes les commandes (`kubectl dba options`)

| Option | Type | Défaut | Description |
| :--- | :--- | :--- | :--- |
| `--as` / `--as-group` / `--as-uid` | `string` / `stringArray` / `string` | `""` | Usurpation d'utilisateur, de groupe (répétable) ou d'UID |
| `--cache-dir` | `string` | `~/.kube/cache` | Répertoire de cache client Kubernetes |
| `--certificate-authority` | `string` | `""` | Chemin du certificat CA pour valider le serveur API |
| `--client-certificate` / `--client-key` | `string` | `""` | Certificat et clé privée client TLS |
| `--cluster` / `--context` / `--user` | `string` | `""` | Sélection du cluster, du contexte ou de l'utilisateur `kubeconfig` |
| `--default-seccomp-profile-type` | `string` | `""` | Profil `seccomp` par défaut |
| `--disable-compression` | `bool` | `false` | Désactive la compression des réponses API |
| `--insecure-skip-tls-verify` | `bool` | `false` | Ignore la validation du certificat serveur HTTPS |
| `--kubeconfig` | `string` | `""` | Chemin du fichier `kubeconfig` |
| `--match-server-version` | `bool` | `false` | Exige une version serveur identique à la version client |
| `-n`, `--namespace` | `string` | Contexte actif | Espace de noms cible de la requête |
| `--password` / `--username` | `string` | `""` | Identifiants d'authentification basique API |
| `--request-timeout` | `string` | `"0"` | Délai maximal par requête API (par exemple `30s`, `2m`, `0` = illimité) |
| `-s`, `--server` | `string` | `""` | Adresse et port du serveur API Kubernetes |
| `--tls-server-name` | `string` | `""` | Nom d'hôte SNI pour la validation du certificat serveur |
| `--token` | `string` | `""` | Jeton Bearer d'authentification API |

## 4. Commandes cœur `kubectl-dba`

| Commande | Syntaxe | Options spécifiques | Description |
| :--- | :--- | :--- | :--- |
| `describe` | `kubectl dba describe (-f FICHIER \| TYPE [NOM] \| TYPE/NOM)` | `--all-namespaces`, `-f/--filename`, `-k/--kustomize`, `-R/--recursive`, `-l/--selector`, `--show-events` (défaut `true`) | Agrège `PetSet`, PVC, Services, Auth Secret, `AppBinding`, supervision et événements |
| `pause` | `kubectl dba pause (-f FICHIER \| TYPE [NOM] \| TYPE/NOM)` | `--all-namespaces`, `-f`, `-k`, `-R`, `-l`, `--only-archiver`, `--only-backupconfig`, `--only-db` | Met en pause la réconciliation de la base, de l'archiveur ou de la sauvegarde |
| `resume` | `kubectl dba resume (-f FICHIER \| TYPE [NOM] \| TYPE/NOM)` | `--all-namespaces`, `-f`, `-k`, `-R`, `-l`, `--only-archiver`, `--only-backupconfig`, `--only-db` | Reprend la réconciliation de l'objet mis en pause |
| `restart` | `kubectl dba restart (-f FICHIER \| TYPE [NOM] \| TYPE/NOM)` | `--all-namespaces`, `-f`, `-k`, `-R`, `-l` | Crée un `OpsRequest` de redémarrage maîtrisé des pods |
| `show-credentials` | `kubectl dba show-credentials (-f FICHIER \| TYPE [NOM] \| TYPE/NOM)` | `--all-namespaces`, `-f`, `-k`, `-R`, `-l` | Affiche les identifiants de connexion de la base |
| `adopt` | `kubectl dba adopt` | `-h/--help` | Intègre sous KubeDB une base existante sur place sans déplacer ses données |
| `dc-dr` | `kubectl dba dc-dr` | `-h/--help` | Opérations PRA inter-centres (bascule planifiée, basculement, autorité, épinglage, diagnostic) |
| `monitor` | `kubectl dba monitor <sous-commande>` | `--prom-svc-name`, `--prom-svc-namespace`, `--prom-svc-port` (défaut `9090`) | Regroupe les contrôles Prometheus et Grafana |
| `monitor check-connection` | `kubectl dba monitor check-connection <moteur> <nom> -n <ns>` | Options parentes `monitor` | Vérifie l'état des cibles Prometheus pour une base (dont `mysql` et `mariadb`) |
| `monitor dashboard` | `kubectl dba monitor dashboard <moteur> <nom> -n <ns> [tableau]` | `-b/--branch` (défaut `master`), `-f/--file`, `-d/--isdb` (défaut `true`), `-u/--url` | Vérifie la présence dans Prometheus des métriques d'un tableau Grafana |
| `monitor get-alerts` | `kubectl dba monitor get-alerts <moteur> <nom> -n <ns>` | Options parentes `monitor` | Liste les alertes Prometheus actives pour une base |

## 5. Les 13 sous-commandes MySQL et MariaDB (`kubectl-dba`)

| Numéro | Sous-commande | Options spécifiques | Exemple |
| :--- | :--- | :--- | :--- |
| 1 | `connect mysql` | `-h/--help` | `kubectl dba connect mysql my-demo -n demo` (session sur le pod primaire) |
| 2 | `connect mariadb` | `-h/--help` | `kubectl dba connect mariadb md-demo -n demo` (session sur le pod primaire) |
| 3 | `data insert mysql` | `-r`, `--rows int` (défaut `100`) | `kubectl dba data insert mysql -n demo sample-mysql --rows 1000` |
| 4 | `data insert mariadb` | `-r`, `--rows int` (défaut `100`) | `kubectl dba data insert mariadb -n demo sample-mariadb --rows 1000` |
| 5 | `data verify mysql` | `-r`, `--rows int` (défaut `100`) | `kubectl dba data verify mysql -n demo sample-mysql --rows 1000` |
| 6 | `data verify mariadb` | `-r`, `--rows int` (défaut `100`) | `kubectl dba data verify mariadb -n demo sample-mariadb --rows 1000` |
| 7 | `data drop mysql` | `-h/--help` | `kubectl dba data drop mysql -n demo sample-mysql` |
| 8 | `data drop mariadb` | `-h/--help` | `kubectl dba data drop mariadb -n demo sample-mariadb` |
| 9 | `debug mysql` | `-o`, `--operator-namespace string` (défaut `"kubedb"`) | `kubectl dba debug mysql -n demo sample-mysql --operator-namespace kubedb` |
| 10 | `debug mariadb` | `-o`, `--operator-namespace string` (défaut `"kubedb"`) | `kubectl dba debug mariadb -n demo sample-mariadb --operator-namespace kubedb` |
| 11 | `exec mysql` | `-c/--command`, `-d/--dbName` (défaut `"mysql"`), `-f/--file` | `kubectl dba exec my my-demo -n demo -f demo.sql` |
| 12 | `exec mariadb` | `-c/--command`, `-d/--dbName` (défaut `"mysql"`), `-f/--file` | `kubectl dba exec md md-demo -n demo -f demo.sql` |
| 13 | `remote-config mysql` | `-d/--dns` (défaut `"localhost"`), `-n/--namespace` (défaut `"default"`), `-p/--pass` (défaut `"password"`), `-u/--user` (défaut `"postgres"`), `-y/--yes` | `kubectl dba remote-config mysql -n demo -u repl -p secret -d db.example.com my-demo` |

## 6. Noms courts `kubectl` et services clients MySQL

### Ressources MySQL sous `kubectl`

| Ressource | Nom court / complet | Groupe API | Commande d'usage courant |
| :--- | :--- | :--- | :--- |
| `MySQL` | `my`, `mysql`, `mysqls` | `kubedb.com/v1` | `kubectl get my -n demo -o wide` |
| `MySQLVersion` | `mysqlversions` | `catalog.kubedb.com/v1alpha1` | `kubectl get mysqlversions` |
| `MySQLOpsRequest` | `mysqlopsrequests` | `ops.kubedb.com/v1alpha1` | `kubectl get mysqlopsrequests -n demo` |
| `MySQLAutoscaler` | `mysqlautoscalers` | `autoscaling.kubedb.com/v1alpha1` | `kubectl get mysqlautoscalers -n demo` |
| `MySQLDatabase` | `mysqldatabases` | `schema.kubedb.com/v1alpha1` | `kubectl get mysqldatabases -n demo` |
| `MySQLMigration` | `mysqlmigrations` | `courier.kubedb.com/v1alpha1` | `kubectl get mysqlmigrations -n demo` |

**NOTE :** `kubectl edit my` utilise l'éditeur défini par `KUBEDB_EDITOR`,
puis `EDITOR`, puis `nano`.

Le webhook rejette toute modification directe des champs immuables
(`apiVersion`, `kind`, `metadata.name`, `metadata.namespace`,
`spec.authSecret`, `spec.init`, `spec.storageType`, `spec.storage`,
`spec.podTemplate.spec.nodeSelector`, `spec.podTemplate.spec.env`).

### Services, labels et ports clients MySQL (`GroupReplication`)

| Objet Kubernetes | Nom généré | Sélecteur / Rôle | Accès SQL |
| :--- | :--- | :--- | :--- |
| Service primaire | `<nom>` (`ClusterIP`, port `3306/TCP`) | `kubedb.com/role: primary` | Lecture et écriture vers le membre primaire |
| Service secondaire | `<nom>-standby` (`ClusterIP`, port `3306/TCP`) | `kubedb.com/role: standby` | Lecture seule (les écritures retournent `ERROR 1290 --super-read-only`) |
| Service headless | `<nom>-pods` (`ClusterIP: None`, port `3306/TCP`) | Tous les pods du `PetSet` | Résolution DNS directe par membre |
| Labels de rôle pod | `mysql.kubedb.com/role` | `primary` ou `secondary` | Mis à jour par le sidecar lors d'un basculement automatique |
| Secret d'authentification | `<nom>-auth` (`kubernetes.io/basic-auth`) | Clés `username` (`root`) et `password` | Identifiants superutilisateur MySQL |

## Sections associées

| Thème | Page |
| :--- | :--- |
| Commandes `kubectl`, `helm`, `mariadb` et `maxctrl` | [Référence CLI et options Helm (MariaDB)](reference-kubectl-helm-maxctrl.md) |
| Installer l'opérateur KubeDB et `kubectl-dba` | [Installer l'opérateur KubeDB avec Helm 3 ou YAML](../../02-guides-pratiques/deploiement/installer-operateur-kubedb-helm.md) |
