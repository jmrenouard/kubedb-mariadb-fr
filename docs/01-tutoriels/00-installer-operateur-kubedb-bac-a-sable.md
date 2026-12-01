# Tutoriel 0 : Installer l'opérateur KubeDB (MySQL et MariaDB) en bac à sable

**Objectif pédagogique :** Installer l'opérateur KubeDB `v2026.11.15` filtré
pour MySQL et MariaDB dans un cluster local, puis installer `kubectl dba`.

**AVERTISSEMENT :** Exécutez ce tutoriel uniquement dans un cluster Kubernetes
local isolé (`kind` ou `minikube`). Ne lancez jamais ces commandes en
production.

## Prérequis

Vérifiez la disponibilité des outils suivants sur votre poste de travail :

- Un cluster Kubernetes local (`kind` ou `minikube`) en version `>= 1.26`.
- Les outils en ligne de commande `kubectl` et `helm` (`v3`) configurés.
- Le gestionnaire `kubectl krew` (`>= v0.4.0`) ou `curl` et `tar` pour le
  binaire précompilé.
- Un accès Internet sortant vers `ghcr.io` et le portail de licences AppsCode.

## Ce que vous allez construire

Au terme de ce tutoriel, vous aurez réalisé quatre étapes clés :

1. Obtenu une licence KubeDB gratuite et préparé un fichier `values` ciblé.
2. Installé le chart OCI unifié KubeDB `v2026.11.15` pour MySQL et MariaDB.
3. Vérifié les quatre pods opérateur ainsi que les catalogues `MySQLVersion`
   et `MariaDBVersion`.
4. Installé et validé le plugin `kubectl dba` (`v0.69.0`) sur votre poste.

### Parcours d'installation du bac à sable

```mermaid
flowchart LR
    LIC["Licence gratuite (license.txt)"] --> HELM["Helm v2026.11.15 (MySQL + MariaDB)"]
    HELM --> PODS["4 pods opérateur (kubedb)"]
    PODS --> CAT["Catalogues MySQLVersion et MariaDBVersion"]
    CAT --> CLI["Plugin kubectl dba (v0.69.0)"]
```

![Parcours d'installation du bac à sable diagram 1](../assets/diagrams/01-tutoriels-00-installer-operateur-kubedb-bac-a-sable-d1.png)

## Étape 1 : Vérifier le cluster local et obtenir une licence gratuite

Confirmez que `kubectl` pointe bien vers votre cluster de bac à sable :

```bash
kubectl cluster-info
kubectl get nodes
```

Résultat attendu :

```text
NAME                 STATUS   ROLES           AGE   VERSION
kind-control-plane   Ready    control-plane   15m   v1.32.0
```

Obtenez ensuite une licence KubeDB gratuite sur le portail officiel AppsCode :

| Ressource | Adresse |
| :--- | :--- |
| Portail de licence gratuite KubeDB | [AppsCode License Server](https://appscode.com/issue-license?p=kubedb) |
| Automatisation CI/CD hors ligne | [offline-license-server](https://github.com/appscode/offline-license-server#offline-license-server) |

Enregistrez le fichier téléchargé sous le nom `license.txt` dans votre dossier
de travail courant.

**NOTE :** En pipeline CI/CD ou en production, utilisez
`offline-license-server` ou `license-proxyserver` au lieu d'un fichier manuel.

## Étape 2 : Installer KubeDB v2026.11.15 pour MySQL et MariaDB

Par défaut, le chart unifié active sept moteurs : `Elasticsearch`, `Kafka`,
`MariaDB`, `MongoDB`, `MySQL`, `Postgres` et `Redis`. En bac à sable, limitez
l'installation aux seuls moteurs `MySQL` et `MariaDB` pour réduire l'empreinte
mémoire.

Enregistrez la configuration suivante dans `values-sandbox.yaml` :

```yaml
# Enable only MySQL and MariaDB feature gates for the sandbox
global:
  featureGates:
    Elasticsearch: false
    Kafka: false
    MariaDB: true
    MongoDB: false
    MySQL: true
    Postgres: false
    Redis: false
```

Installez maintenant l'opérateur KubeDB `v2026.11.15` dans l'espace de noms
`kubedb` avec Helm 3 :

```bash
# Install the unified KubeDB v2026.11.15 chart scoped to MySQL and MariaDB
helm upgrade -i kubedb oci://ghcr.io/appscode-charts/kubedb \
  --version v2026.11.15 \
  --namespace kubedb --create-namespace \
  --set-file global.license=./license.txt \
  --values values-sandbox.yaml \
  --wait --burst-limit=10000 --debug
```

Résultat attendu :

```text
NAME: kubedb
NAMESPACE: kubedb
STATUS: deployed
REVISION: 1
```

## Étape 3 : Vérifier les quatre pods opérateur et les catalogues

Vérifiez que les quatre composants principaux de l'opérateur démarrent dans
l'espace de noms `kubedb` :

```bash
kubectl get pods -n kubedb -l app.kubernetes.io/instance=kubedb
```

Résultat attendu :

```text
NAME                                            READY   STATUS    RESTARTS   AGE
kubedb-kubedb-autoscaler-b5dd47dc5-bxnrq        1/1     Running   0          48s
kubedb-kubedb-ops-manager-6f766b86c6-h9m66      1/1     Running   0          48s
kubedb-kubedb-provisioner-6fd44d5784-d8v9c      1/1     Running   0          48s
kubedb-kubedb-webhook-server-6cf469bdf4-72wvz   1/1     Running   0          48s
```

Contrôlez ensuite les CRD enregistrées et les catalogues de versions MySQL et
MariaDB créés par le sous-chart `kubedb-catalog` :

```bash
kubectl get crd -l app.kubernetes.io/name=kubedb
kubectl get mysqlversions
kubectl get mariadbversions
```

Résultat attendu (extrait des catalogues) :

```text
NAME            VERSION   DISTRIBUTION   DB_IMAGE                                      DEPRECATED   AGE
5.7.42-debian   5.7.42    Official       ghcr.io/appscode-images/mysql:5.7.42-debian                1m
...
8.4.8           8.4.8     Official       ghcr.io/appscode-images/mysql:8.4.8-oracle                 1m
9.7.1           9.7.1     Official       ghcr.io/appscode-images/mysql:9.7.1-oracle                 1m

NAME      VERSION   DB_IMAGE                                        DEPRECATED   AGE
10.4.32   10.4.32   ghcr.io/appscode-images/mariadb:10.4.32-focal                1m
...
11.8.5    11.8.5    ghcr.io/appscode-images/mariadb:11.8.5-noble                 1m
12.3.2    12.3.2    ghcr.io/appscode-images/mariadb:12.3.2-noble                 1m
```

## Étape 4 : Installer le plugin kubectl dba (v0.69.0)

Le plugin `kubectl dba` simplifie l'inspection (`describe`), la connexion
(`connect`) et la gestion quotidienne des bases KubeDB. Choisissez l'une des
deux méthodes suivantes.

### Option A : Installer via Krew (recommandé)

Mettez à jour Krew (`v0.4.0` ou supérieur), ajoutez l'index `appscode` et
installez `appscode/dba` :

```bash
# Upgrade Krew and install the KubeDB kubectl-dba plugin
kubectl krew upgrade
kubectl krew index add appscode https://github.com/appscode/krew-index.git
kubectl krew update
kubectl krew install appscode/dba
kubectl dba version
```

### Option B : Installer le binaire précompilé v0.69.0

Téléchargez l'archive `v0.69.0` adaptée à votre système et placez le binaire
dans `/usr/local/bin/kubectl-dba` :

```bash
# Install kubectl-dba v0.69.0 on Linux amd64
curl -o kubectl-dba.tar.gz -fsSL \
  https://github.com/kubedb/cli/releases/download/v0.69.0/kubectl-dba-linux-amd64.tar.gz \
  && tar zxvf kubectl-dba.tar.gz \
  && chmod +x kubectl-dba-linux-amd64 \
  && sudo mv kubectl-dba-linux-amd64 /usr/local/bin/kubectl-dba \
  && rm kubectl-dba.tar.gz LICENSE.md

# Verify installed plugin version
kubectl dba version
```

**NOTE :** Sur macOS 64 bits, remplacez `kubectl-dba-linux-amd64` par
`kubectl-dba-darwin-amd64` dans la commande ci-dessus.

Résultat attendu :

```text
Version = v0.69.0
```

Votre bac à sable KubeDB est prêt pour déployer vos premières bases MariaDB ou
MySQL.

## Étape 5 : Nettoyer le bac à sable (optionnel)

Si vous enchaînez avec les tutoriels MariaDB ou MySQL, conservez l'opérateur
installé et passez directement aux prochaines étapes.

Pour désinstaller entièrement le bac à sable après vos tests, exécutez ces
commandes :

```bash
# Uninstall the KubeDB Helm release and clean up CRDs in the sandbox
helm uninstall kubedb --namespace kubedb
kubectl get crd -o name | grep kubedb.com | xargs kubectl delete
kubectl delete ns kubedb

# Remove the kubectl-dba plugin if installed with Krew
kubectl krew uninstall dba
```

## Prochaines étapes

| Objectif | Page |
| :--- | :--- |
| Déployer une base MariaDB 12.3.2 autonome | [Tutoriel 1 : Démarrage rapide MariaDB](01-demarrage-rapide-mariadb-autonome.md) |
| Déployer une base MySQL 9.7.1 autonome | [Tutoriel 6 : Démarrage rapide MySQL 9.7.1](06-demarrage-rapide-mysql-autonome.md) |
| Installer l'opérateur en production (Helm ou YAML) | [Installer l'opérateur KubeDB](../02-guides-pratiques/deploiement/installer-operateur-kubedb-helm.md) |
| Explorer toutes les valeurs Helm et Feature Gates | [Valeurs Helm et Feature Gates](../03-reference/configuration/valeurs-helm-et-feature-gates-operateur.md) |
| Comprendre les microservices du plan de contrôle | [Architecture globale de l'opérateur](../04-explications/vue-architecture/architecture-operateur-kubedb-mysql-mariadb.md) |
