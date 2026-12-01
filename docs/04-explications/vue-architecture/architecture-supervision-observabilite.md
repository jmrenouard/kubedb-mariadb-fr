# Architecture d'observabilité Prometheus, Panopticon et Grafana

L'observabilité de KubeDB MariaDB `v2026.11.15` repose sur deux flux de
télémétrie complémentaires. Un sidecar exporte les compteurs internes du
moteur MariaDB, tandis que Panopticon expose l'état Kubernetes de la CRD.

## Flux de collecte côté base de données

Lorsque la section `spec.monitor` est configurée sur un objet `MariaDB`,
l'opérateur injecte un conteneur sidecar `mysqld_exporter` dans chaque pod.
Il crée également un Service dédié nommé `<nom-mariadb>-stats`.

![Supervision](../../assets/architecture/database-monitoring-overview.svg)

Ce Service `ClusterIP` porte le label `kubedb.com/role=stats` et expose le
point de terminaison `/metrics` (port `9104` ou `56790` selon la
configuration de `spec.monitor.prometheus.exporter.port`).

## Deux canaux de métriques dans v2026.11.15

La pile d'observabilité `v2026.11.15` combine `kube-prometheus-stack`
(Prometheus, Prometheus Operator, Alertmanager et Grafana `7.5.5`) avec les
opérateurs AppsCode `kubedb-metrics`, Panopticon et Grafana Operator.

```mermaid
flowchart LR
    subgraph DB["Namespace base (demo)"]
        Pod["Pod MariaDB + mysqld_exporter"]
        Stats["Service stats (9104 ou 56790)"]
        SM["ServiceMonitor (release: prometheus)"]
        Pod --> Stats
        SM -.-> Stats
    end

    subgraph KubeOps["Namespace kubeops"]
        KMet["kubedb-metrics (MetricsConfiguration)"]
        Pan["Panopticon v2026.4.30 (phases CRD)"]
        GOp["grafana-operator v2026.6.12"]
        GDash["kubedb-grafana-dashboards (4 CR)"]
        KMet --> Pan
        GDash --> GOp
    end

    subgraph Mon["Namespace monitoring"]
        Prom["Prometheus (kube-prometheus-stack)"]
        Graf["Grafana 7.5.5"]
        AB["AppBinding (monitoring.appscode.com/grafana)"]
        Prom -->|"Source de donnees"| Graf
        AB -.-> Graf
    end

    Stats -->|"Collecte SQL et Galera"| Prom
    Pan -->|"Metriques statut et alertes"| Prom
    GOp -->|"Synchronisation JSON"| AB
```

![Deux canaux de métriques dans v2026.11.15 diagram 1](../../assets/diagrams/04-explications-vue-architecture-architecture-supervision-observabilite-d1.png)

Chaque canal remplit un rôle précis dans les tableaux de bord et les
alertes :

- **Sidecar `mysqld_exporter` :** publie les requêtes par seconde (QPS),
  connexions actives, tampon InnoDB, E/S disque, trafic réseau et états
  `wsrep` Galera.
- **`kubedb-metrics` + Panopticon (`v2026.4.30`) :** `kubedb-metrics`
  génère les objets `MetricsConfiguration` que Panopticon traduit en
  métriques de phase, version, `requireSSL` et `deletionPolicy`.

Panopticon reste facultatif si vous collectez uniquement les métriques
brutes du moteur SQL dans Prometheus. En revanche, les panneaux de statut
Grafana et les alertes sur phase exigent Panopticon avant `kubedb-metrics`.

## Modes de découverte Prometheus

Le champ `spec.monitor.agent` sélectionne le mécanisme de découverte des
cibles de collecte :

| Mode d'agent | Mécanisme de découverte | Cas d'usage |
| :--- | :--- | :--- |
| `prometheus.io/operator` | KubeDB crée un `ServiceMonitor` portant les labels `serviceMonitor.labels` (`release: prometheus`) | Standard production avec `kube-prometheus-stack` |
| `prometheus.io/builtin` | KubeDB annote le Service `<nom>-stats` pour le scraping natif Prometheus | Serveur Prometheus autonome sans Operator |

En mode `prometheus.io/operator`, la cible apparaît dans Prometheus
uniquement si deux sélecteurs concordent : `serviceMonitorSelector` sur les
labels du `ServiceMonitor` et `serviceMonitorNamespaceSelector` sur ceux du
namespace applicatif.

## Provisionnement des tableaux de bord Grafana

KubeDB propose deux stratégies pour livrer les quatre tableaux de bord
officiels MariaDB dans Grafana :

- **Option A — Déclarative via `grafana-operator` (`v2026.6.12`) :** un
  objet `AppBinding` (`type: monitoring.appscode.com/grafana`) déclare
  l'URL et le jeton d'administration Grafana. Le chart
  `kubedb-grafana-dashboards` crée quatre ressources
  `grafanadashboards.openviz.dev` synchronisées jusqu'au statut `Current`.
- **Option B — Importation JSON manuelle :** les quatre fichiers JSON du
  dépôt `appscode/grafana-dashboards` (`mariadb_summary.json`,
  `mariadb_pod.json`, `mariadb_databases.json` et `mariadb_galera.json`)
  sont importés directement dans Grafana.

Avec l'Option A en cluster multi-moteurs, utilisez une release Helm dédiée
(`kubedb-grafana-dashboards-mariadb`). Helm évite ainsi de supprimer les
tableaux d'autres moteurs lors des mises à niveau.

## Couverture des quatre tableaux de bord MariaDB

Tous les tableaux exposent les variables `namespace` et `app`, complétées
par `pod` sur les vues Pod et Database.

| Tableau de bord | Indicateurs clés observés |
| :--- | :--- |
| **KubeDB / MariaDB / Summary** | Phase CRD, version, TLS, politique de suppression, quotas CPU/mémoire |
| **KubeDB / MariaDB / Pod** | Disponibilité par pod, descripteurs de fichiers, connexions et threads |
| **KubeDB / MariaDB / Database** | Statut service, taille cluster, QPS, connexions max, E/S disque et réseau |
| **KubeDB / MariaDB / Galera Cluster** | État local `wsrep`, `wsrep_ready`, contrôle de flux, octets répliqués et conflits |

Le tableau **Galera Cluster** s'applique exclusivement aux déploiements en
mode `GaleraCluster`.

## Sections associées

| Thème | Document |
| :--- | :--- |
| Prise en main guidée | [Superviser MariaDB avec Prometheus et Grafana](../../01-tutoriels/04-superviser-mariadb-prometheus-grafana.md) |
| Guide opérationnel | [Configurer Prometheus et Grafana](../../02-guides-pratiques/exploitation/configurer-supervision-prometheus-grafana.md) |
| Spécifications détaillées | [Référence supervision, Panopticon et Grafana](../../03-reference/configuration/specification-supervision-et-grafana.md) |
