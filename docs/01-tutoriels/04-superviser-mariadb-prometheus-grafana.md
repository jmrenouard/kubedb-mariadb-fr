# Superviser MariaDB avec Prometheus et les tableaux de bord Grafana

**Objectif pédagogique :** Déployer la pile Prometheus et Grafana, collecter
les métriques d'une base MariaDB 12.3.2 et explorer les 4 tableaux de bord
KubeDB.

**AVERTISSEMENT :** Exécutez cette leçon uniquement dans un cluster Kubernetes
local isolé. Ne lancez jamais ces commandes en production.

## Prérequis

Vérifiez les éléments suivants avant de démarrer le laboratoire :

- Un cluster Kubernetes local (`kind` ou `minikube`), `kubectl` et `helm`
  configurés.
- KubeDB v2026.11.15 installé avec l'option `--set kubedb-metrics.enabled=true`.
- Un fichier de licence KubeDB si vous installez Panopticon pour les panneaux
  d'état.

## Ce que vous allez construire

Au terme de ce tutoriel, vous disposerez d'une chaîne complète d'observabilité :

1. La pile `kube-prometheus-stack` (Prometheus, Alertmanager, Grafana `7.5.5`)
   et Panopticon `v2026.4.30` dans le bac à sable.
2. Une instance MariaDB `12.3.2` exposant ses métriques via `ServiceMonitor`.
3. Les 4 tableaux de bord Grafana KubeDB importés automatiquement ou par JSON.

## Étape 1 : Déployer la pile Prometheus, Grafana et Panopticon

Créez les espaces de noms `monitoring` et `demo` :

```bash
kubectl create ns monitoring
kubectl create ns demo
```

Installez `kube-prometheus-stack` avec Grafana `7.5.5` puis identifiez le label
`serviceMonitorSelector` :

```bash
helm repo add prometheus-community \
  https://prometheus-community.github.io/helm-charts
helm repo update

helm upgrade --install prometheus prometheus-community/kube-prometheus-stack \
  --namespace monitoring \
  --set grafana.image.tag=7.5.5

kubectl get pods -n monitoring
kubectl get prometheus -n monitoring \
  -o jsonpath='{.items[0].spec.serviceMonitorSelector}'
```

Résultat attendu :

```text
{"matchLabels":{"release":"prometheus"}}
```

Installez Panopticon `v2026.4.30` (requis pour les panneaux d'état et de phase
dans Grafana) :

```bash
helm repo add appscode https://charts.appscode.com/stable/
helm repo update

helm upgrade --install panopticon appscode/panopticon \
  --version v2026.4.30 \
  --namespace kubeops --create-namespace \
  --set monitoring.enabled=true \
  --set monitoring.agent=prometheus.io/operator \
  --set monitoring.serviceMonitor.labels.release=prometheus \
  --set-file license=/path/to/kubedb-license.txt \
  --wait --timeout 5m0s
```

**NOTE :** Panopticon lit les objets `MetricsConfiguration` créés par
`kubedb-metrics`. Installez Panopticon avant d'activer `kubedb-metrics` si vous
utilisez les panneaux d'état Grafana.

## Étape 2 : Déployer MariaDB 12.3.2 avec ServiceMonitor

Enregistrez ce manifeste dans `mariadb-grafana-demo.yaml` puis appliquez-le :

```yaml
apiVersion: kubedb.com/v1
kind: MariaDB
metadata:
  name: mariadb-grafana-demo
  namespace: demo
spec:
  version: "12.3.2"
  deletionPolicy: WipeOut
  storage:
    storageClassName: "standard"
    accessModes:
      - ReadWriteOnce
    resources:
      requests:
        storage: 1Gi
  monitor:
    agent: prometheus.io/operator
    prometheus:
      serviceMonitor:
        labels:
          release: prometheus
        interval: 10s
```

```bash
kubectl apply -f mariadb-grafana-demo.yaml
kubectl wait -n demo mariadb/mariadb-grafana-demo \
  --for=jsonpath='{.status.phase}'=Ready --timeout=10m
```

Vérifiez la création du service `-stats` et du `ServiceMonitor` portant le label
`release: prometheus` :

```bash
kubectl get svc -n demo --selector="app.kubernetes.io/instance=mariadb-grafana-demo"
kubectl get servicemonitor -n demo mariadb-grafana-demo-stats \
  -o jsonpath='{.metadata.labels}'
```

Résultat attendu :

```text
NAME                         TYPE        CLUSTER-IP   PORT(S)    AGE
mariadb-grafana-demo         ClusterIP   10.96.10.1   3306/TCP   2m
mariadb-grafana-demo-stats   ClusterIP   10.96.10.2   9104/TCP   2m
{"release":"prometheus", ...}
```

## Étape 3 : Vérifier la collecte dans Prometheus

Redirigez le port `9090` vers le pod Prometheus :

```bash
kubectl port-forward -n monitoring \
  prometheus-prometheus-kube-prometheus-prometheus-0 9090
```

Ouvrez `http://localhost:9090/targets` dans votre navigateur. Confirmez que la
cible `mariadb-grafana-demo-stats` affiche l'état **UP**.

![Cible Prometheus](../assets/screenshots/mariadb-prom-targets.png)

## Étape 4 : Se connecter à Grafana

Dans un autre terminal, redirigez le service Grafana sur le port local `3000` et
affichez le mot de passe `admin` :

```bash
kubectl port-forward -n monitoring svc/prometheus-grafana 3000:80
kubectl get secret -n monitoring prometheus-grafana \
  -o jsonpath='{.data.admin-password}' | base64 -d
```

Ouvrez `http://localhost:3000` et connectez-vous avec l'utilisateur `admin` et
le mot de passe récupéré.

![Connexion Grafana](../assets/screenshots/mariadb-grafana-login.png)

Après authentification, la page d'accueil Grafana s'affiche.

![Accueil Grafana](../assets/screenshots/mariadb-grafana-home.png)

**NOTE :** Avec `kube-prometheus-stack`, Prometheus est déjà configuré comme
source de données par défaut. Pour une autre instance Grafana, ajoutez
`http://prometheus-operated.monitoring.svc:9090` dans **Connections** > **Data
sources**.

## Étape 5 : Importer les tableaux de bord Grafana

### Option A : Import automatique via grafana-operator

Installez `appscode/grafana-operator` (`v2026.6.12`) dans `kubeops` :

```bash
helm upgrade --install grafana-operator appscode/grafana-operator \
  --version v2026.6.12 \
  --namespace kubeops --create-namespace
```

Générez un jeton API Grafana, créez le secret `grafana-admin-token`, puis
déclarez l'objet `AppBinding` :

```bash
# Generate a Grafana Admin API key via local port-forward
kubectl port-forward -n monitoring svc/prometheus-grafana 3000:80 &
curl -s -X POST -H "Content-Type: application/json" \
  -u admin:<grafana_password> \
  http://localhost:3000/api/auth/keys \
  -d '{"name":"kubedb-dashboards","role":"Admin"}'
kill %1

kubectl create secret generic grafana-admin-token -n monitoring \
  --from-literal=token='<key-from-above>'
```

```yaml
apiVersion: appcatalog.appscode.com/v1alpha1
kind: AppBinding
metadata:
  name: grafana
  namespace: monitoring
spec:
  type: monitoring.appscode.com/grafana
  clientConfig:
    url: http://prometheus-grafana.monitoring.svc:80
  secret:
    name: grafana-admin-token
```

Appliquez cet `AppBinding`, préparez le chart `kubedb-grafana-dashboards` filtré
sur `mariadb`, puis déployez la release dédiée :

```bash
kubectl apply -f grafana-appbinding.yaml

# Keep only MariaDB dashboards before packaging the chart
helm pull appscode/kubedb-grafana-dashboards --version v2026.7.10 --untar
cd kubedb-grafana-dashboards/dashboards
ls | grep -v '^mariadb$' | xargs rm -rf
cd ../..

helm package kubedb-grafana-dashboards
helm upgrade -i kubedb-grafana-dashboards-mariadb \
  ./kubedb-grafana-dashboards-v2026.7.10.tgz \
  -n kubeops --create-namespace \
  --set grafana.name=grafana \
  --set grafana.namespace=monitoring
```

Vérifiez la synchronisation des 4 ressources `GrafanaDashboard` :

```bash
kubectl get grafanadashboards.openviz.dev -n kubeops | grep -i mariadb
```

Résultat attendu :

```text
NAME                                    TITLE                               SYNCED    AGE
grafana-kubedb-mariadb-summary          KubeDB / MariaDB / Summary          Current   30s
grafana-kubedb-mariadb-pod              KubeDB / MariaDB / Pod              Current   30s
grafana-kubedb-mariadb-database         KubeDB / MariaDB / Database         Current   30s
grafana-kubedb-mariadb-galera-cluster   KubeDB / MariaDB / Galera-Cluster   Current   30s
```

### Option B : Import manuel des fichiers JSON

Téléchargez les 4 fichiers depuis le dossier `mariadb/` du dépôt
`appscode/grafana-dashboards` :

| Fichier JSON | Tableau de bord |
| :--- | :--- |
| `mariadb_summary.json` | KubeDB / MariaDB / Summary |
| `mariadb_pod.json` | KubeDB / MariaDB / Pod |
| `mariadb_databases.json` | KubeDB / MariaDB / Database |
| `mariadb_galera.json` | KubeDB / MariaDB / Galera Cluster |

Dans Grafana, cliquez sur `+` > **Import**, sélectionnez **Upload JSON file**,
choisissez votre source Prometheus, puis validez avec **Import**.

![Import JSON](../assets/screenshots/mariadb-grafana-import.png)

## Étape 6 : Explorer les 4 tableaux de bord

Filtrez les vues avec les listes déroulantes `namespace` (`demo`), `app`
(`mariadb-grafana-demo`) et `pod` (`All` ou un pod précis).

### KubeDB / MariaDB / Summary

Ce tableau présente l'état global : statut, version, transport sécurisé,
politique de suppression, nombre de nœuds et quotas CPU/mémoire.

![Synthèse MariaDB](../assets/screenshots/mariadb-grafana-summary.png)

### KubeDB / MariaDB / Pod

Ce tableau détaille un pod précis : disponibilité, QPS, tampon InnoDB, CPU,
mémoire, descripteurs de fichiers, connexions et threads clients.

![Pods MariaDB](../assets/screenshots/mariadb-grafana-pod.png)

### KubeDB / MariaDB / Database

Ce tableau regroupe la santé du service, la taille du cluster, les QPS, les
connexions actives et les débits disque et réseau.

![Bases MariaDB](../assets/screenshots/mariadb-grafana-database.png)

### KubeDB / MariaDB / Galera Cluster

Ce tableau suit les métriques Galera (`GaleraCluster`) : taille du cluster, état
`wsrep`, disponibilité `wsrep_ready`, contrôle de flux et conflits de
certification.

![Galera MariaDB](../assets/screenshots/mariadb-grafana-galera.png)

## Étape 7 : Nettoyer le bac à sable

Supprimez l'instance MariaDB, les releases Helm et les espaces de noms de test :

```bash
# Remove MariaDB instance and test namespace
kubectl delete mariadb -n demo mariadb-grafana-demo
kubectl delete ns demo

# Uninstall dashboards chart and operators
helm uninstall kubedb-grafana-dashboards-mariadb -n kubeops
helm uninstall grafana-operator -n kubeops
helm uninstall prometheus -n monitoring
helm uninstall panopticon -n kubeops
kubectl delete ns monitoring kubeops
```

## Prochaines étapes

| Objectif | Page |
| :--- | :--- |
| Découvrir le branchement rapide de bases | [Créer votre première branche MariaDB](05-creer-branche-mariadb-courier.md) |
| Déployer la supervision en production | [Configurer Prometheus et Grafana](../02-guides-pratiques/exploitation/configurer-supervision-prometheus-grafana.md) |
| Parcourir les guides pratiques | [Guides pratiques](../02-guides-pratiques/index.md) |
| Vérifier tous les champs de supervision et tableaux | [Référence supervision et Grafana](../03-reference/configuration/specification-supervision-et-grafana.md) |
| Consulter la référence complète | [Référence technique](../03-reference/index.md) |
| Comprendre le pipeline d'observabilité | [Pile de supervision et observabilité](../04-explications/vue-architecture/architecture-supervision-observabilite.md) |
| Explorer toutes les explications | [Explications](../04-explications/index.md) |
