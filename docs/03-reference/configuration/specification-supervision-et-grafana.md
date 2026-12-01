# Référence de supervision, Panopticon et tableaux de bord Grafana

Spécifications des champs `spec.monitor`, des agents Prometheus, des charts
Helm (`kube-prometheus-stack`, Panopticon `v2026.4.30`, `grafana-operator`
`v2026.6.12`) et des 4 tableaux de bord Grafana MariaDB.

## 1. Spécification `MariaDB.spec.monitor`

| Champ | Requis | Valeurs / Défaut | Description |
| :--- | :--- | :--- | :--- |
| `spec.monitor.agent` | Oui | `prometheus.io/operator` \| `prometheus.io/builtin` | Sélectionne l'agent Prometheus cible. |
| `spec.monitor.prometheus.exporter.port` | Non | `9104` ou `56790` | Port TCP exposé par le sidecar `mysqld_exporter` et le service `<name>-stats`. |
| `spec.monitor.prometheus.exporter.args` | Non | `[]string` | Arguments supplémentaires transmis au sidecar exportateur. |
| `spec.monitor.prometheus.exporter.env` | Non | `[]EnvVar` | Variables d'environnement du conteneur exportateur. |
| `spec.monitor.prometheus.exporter.resources` | Non | `ResourceRequirements` | Requêtes et limites CPU/mémoire du sidecar exportateur. |
| `spec.monitor.prometheus.exporter.securityContext` | Non | `SecurityContext` | Contexte de sécurité du conteneur exportateur. |
| `spec.monitor.prometheus.serviceMonitor.labels` | Non | `release: prometheus` | Labels apposés sur le `ServiceMonitor` pour correspondre à `serviceMonitorSelector`. |
| `spec.monitor.prometheus.serviceMonitor.interval` | Non | `10s` | Fréquence de collecte Prometheus sur `/metrics`. |

## 2. Comparaison des agents Prometheus

| Propriété | `prometheus.io/operator` | `prometheus.io/builtin` |
| :--- | :--- | :--- |
| Objet de découverte créé | `ServiceMonitor` (`monitoring.coreos.com/v1`) `<name>-stats` | Annotations sur le Service `<name>-stats` |
| Annotations sur `<name>-stats` | `monitoring.appscode.com/agent: prometheus.io/operator` | `prometheus.io/scrape: true`, `prometheus.io/path: /metrics`, `prometheus.io/port: 56790` |
| Sélecteur Prometheus requis | `serviceMonitorSelector` + `serviceMonitorNamespaceSelector` | Job `kubernetes_sd_configs` (`role: endpoints`) filtrant `.*-stats` |
| Étiquette de rôle du Service | `kubedb.com/role=stats` | `kubedb.com/role=stats` |
| Compatibilité Panopticon | Complète (`monitoring.agent=prometheus.io/operator`) | Non utilisé pour les CR `ServiceMonitor` |

## 3. Composants et versions de la pile d'observabilité (`v2026.11.15`)

| Composant / Chart Helm | Dépôt | Version / Tag | Espace de noms | Rôle |
| :--- | :--- | :--- | :--- | :--- |
| KubeDB (`kubedb-metrics.enabled=true`) | `appscode` | `v2026.11.15` | `kubedb` | Crée les objets `MetricsConfiguration` lus par Panopticon. |
| `prometheus-community/kube-prometheus-stack` | `prometheus-community` | `grafana.image.tag=7.5.5` | `monitoring` | Installe Prometheus, Prometheus Operator, Alertmanager et Grafana. |
| `appscode/panopticon` | `appscode` | `v2026.4.30` | `kubeops` | Expose statut, phase et version des ressources KubeDB (optionnel pour la collecte brute, requis pour les panneaux d'état et alertes de phase). |
| `appscode/grafana-operator` | `appscode` | `v2026.6.12` | `kubeops` | Synchronise les ressources `GrafanaDashboard` vers Grafana via `AppBinding`. |
| `appscode/kubedb-grafana-dashboards` | `appscode` | `v2026.7.10` | `kubeops` | Déploie les CR `grafanadashboards.openviz.dev` (utiliser une release dédiée `kubedb-grafana-dashboards-mariadb`). |

## 4. Spécification `AppBinding` Grafana pour `grafana-operator`

| Champ | Valeur | Description |
| :--- | :--- | :--- |
| `apiVersion` / `kind` | `appcatalog.appscode.com/v1alpha1` / `AppBinding` | Déclaration de l'instance Grafana cible. |
| `spec.type` | `monitoring.appscode.com/grafana` | Type reconnu par `grafana-operator`. |
| `spec.clientConfig.url` | `http://prometheus-grafana.monitoring.svc:80` | URL interne du service Grafana. |
| `spec.secret.name` | `grafana-admin-token` | Secret contenant la clé `token` générée via `POST /api/auth/keys` (rôle `Admin`). |

Paramètres Helm du chart `kubedb-grafana-dashboards` :
`--set grafana.name=grafana` et `--set grafana.namespace=monitoring`.

## 5. Catalogue des 4 tableaux de bord Grafana MariaDB

Sources JSON : dossier `mariadb/` du dépôt `appscode/grafana-dashboards`.

| Fichier JSON | Nom de la CR (`grafanadashboards.openviz.dev`) | Titre dans Grafana | Métriques et panneaux principaux |
| :--- | :--- | :--- | :--- |
| `mariadb_summary.json` | `grafana-kubedb-mariadb-summary` | `KubeDB / MariaDB / Summary` | Statut, version, TLS (`Require Secure Transport`), `Deletion Policy`, total de nœuds, requêtes/limites et utilisation CPU/mémoire. |
| `mariadb_pod.json` | `grafana-kubedb-mariadb-pod` | `KubeDB / MariaDB / Pod` | Synthèse pod, disponibilité, QPS, taille du tampon InnoDB, CPU, mémoire, descripteurs de fichiers, connexions et threads clients. |
| `mariadb_databases.json` | `grafana-kubedb-mariadb-database` | `KubeDB / MariaDB / Database` | Statut/disponibilité par pod, taille et état du cluster (`Primary`/`Non-Primary`), QPS, connexions vs maximum, I/O disque et réseau. |
| `mariadb_galera.json` | `grafana-kubedb-mariadb-galera-cluster` | `KubeDB / MariaDB / Galera-Cluster` | Taille Galera, état local `wsrep` (`Synced`, `Donor`, `Joiner`), `wsrep_ready`, pause de contrôle de flux, octets répliqués et conflits de certification. |

### Variables de filtrage Grafana

| Variable | Tableaux concernés | Valeur attendue |
| :--- | :--- | :--- |
| `namespace` | Tous les tableaux | Espace de noms Kubernetes de l'instance (par exemple `demo`). |
| `app` | Tous les tableaux | Nom de la ressource `MariaDB` (par exemple `mariadb-grafana-demo`). |
| `pod` | `Pod` et `Database` | Nom d'un pod précis ou `All` pour une vue agrégée. |

## Sections associées

| Thème | Page |
| :--- | :--- |
| Configurer Prometheus et Grafana | [Configurer Prometheus et Grafana](../../02-guides-pratiques/exploitation/configurer-supervision-prometheus-grafana.md) |
| Comprendre le pipeline de télémétrie | [Pile de supervision et observabilité](../../04-explications/vue-architecture/architecture-supervision-observabilite.md) |
