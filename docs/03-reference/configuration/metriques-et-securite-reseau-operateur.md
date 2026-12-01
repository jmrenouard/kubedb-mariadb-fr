# Métriques de l'opérateur (:8443/metrics) et flux réseau obligatoires

Catalogue des métriques Prometheus exportées par l'Extension API Server de
l'opérateur KubeDB sur `:8443/metrics`, options `global.networkPolicy`, 5 flux
internes obligatoires et ports réseau.

## 1. Paramètres Helm de supervision de l'opérateur

Le pod opérateur expose un Extension API Server sécurisé par TLS sur le port
`8443` (`/metrics`) via le point d'accès `api` du Service `kubedb` (`443` vers
`8443`).

| Clé Helm | Valeurs acceptées | Défaut | Description |
| :--- | :--- | :--- | :--- |
| `monitoring.enabled` | `true` ou `false` | `false` | Active la supervision du pod opérateur KubeDB |
| `monitoring.agent` | `prometheus.io/builtin` ou `prometheus.io/operator` | `none` | Sélectionne l'agent Prometheus utilisé pour collecter l'opérateur |
| `monitoring.prometheus.namespace` | Tout espace de noms | Espace de noms de l'opérateur | Espace de noms cible où réside le serveur Prometheus et où le Secret `kubedb-apiserver-cert` est créé |
| `monitoring.serviceMonitor.labels` | Carte clé/valeur | Helm : `app: <nom>`, `release: <release>`. Script : `app: kubedb` | Labels appliqués au `ServiceMonitor` `kubedb-servicemonitor` (agent `prometheus.io/operator`) |
| `global.monitoring.agent` | `prometheus.io`, `prometheus.io/operator`, `prometheus.io/builtin` | `""` | Surcharge globale de l'agent de supervision dans `values.yaml` |
| `global.monitoring.serviceMonitor.labels` | Carte clé/valeur | `monitoring.appscode.com/prometheus: auto` | Labels globaux appliqués aux `ServiceMonitor` générés |

### Ressources de collecte générées selon l'agent

| Agent | Ressources configurées | Paramètres TLS et authentification |
| :--- | :--- | :--- |
| `prometheus.io/builtin` | Annotations sur le Service `kubedb` : `prometheus.io/scrape: "true"`, `prometheus.io/path: /metrics`, `prometheus.io/port: "8443"`, `prometheus.io/scheme: https` | `ca_file: /etc/prometheus/secret/kubedb-apiserver-cert/tls.crt`, `server_name: kubedb.kubedb.svc`, `bearer_token_file: /var/run/secrets/kubernetes.io/serviceaccount/token` |
| `prometheus.io/operator` | Objet `ServiceMonitor` `kubedb-servicemonitor` (`monitoring.coreos.com/v1`) ciblant le port `api` (`scheme: https`) | Secret `kubedb-apiserver-cert` monté via `Prometheus.spec.secrets[]` (`caFile: /etc/prometheus/secrets/kubedb-apiserver-cert/tls.crt`, `serverName: kubedb.kubedb.svc`) |

## 2. Catalogue complet des métriques exportées (`:8443/metrics`)

### Métriques API Server (7 métriques)

| Nom de métrique | Description |
| :--- | :--- |
| `apiserver_audit_event_total` | Compteur des événements d'audit générés et transmis au backend d'audit |
| `apiserver_client_certificate_expiration_seconds` | Distribution de la durée de vie restante du certificat client authentifiant une requête |
| `apiserver_current_inflight_requests` | Nombre maximal de requêtes simultanées en cours sur la dernière seconde par type de requête |
| `apiserver_request_count` | Compteur des requêtes API ventilé par verbe, ressource API, client, type de contenu et code HTTP |
| `apiserver_request_latencies` | Distribution de latence de réponse en microsecondes par verbe, ressource et sous-ressource |
| `apiserver_request_latencies_summary` | Synthèse des latences de réponse en microsecondes par verbe, ressource et sous-ressource |
| `authenticated_user_requests` | Compteur des requêtes authentifiées ventilé par nom d'utilisateur |

### Métriques Go (25 métriques)

| Nom de métrique | Description |
| :--- | :--- |
| `go_gc_duration_seconds` | Synthèse des durées d'invocation du ramasse-miettes Go |
| `go_goroutines` | Nombre courant de goroutines actives |
| `go_memstats_alloc_bytes` | Octets alloués sur le tas et toujours utilisés |
| `go_memstats_alloc_bytes_total` | Total cumulé d'octets alloués, y compris ceux libérés |
| `go_memstats_buck_hash_sys_bytes` | Octets utilisés par la table de hachage de profilage |
| `go_memstats_frees_total` | Nombre total d'opérations de libération mémoire |
| `go_memstats_gc_sys_bytes` | Octets réservés aux métadonnées système du ramasse-miettes |
| `go_memstats_heap_alloc_bytes` | Octets du tas alloués et actuellement utilisés |
| `go_memstats_heap_idle_bytes` | Octets du tas inactifs en attente de réutilisation |
| `go_memstats_heap_inuse_bytes` | Octets du tas en cours d'utilisation |
| `go_memstats_heap_objects` | Nombre courant d'objets alloués sur le tas |
| `go_memstats_heap_released_bytes_total` | Total d'octets du tas restitués au système d'exploitation |
| `go_memstats_heap_sys_bytes` | Octets du tas obtenus du système d'exploitation |
| `go_memstats_last_gc_time_seconds` | Horodatage Unix (secondes depuis 1970) du dernier ramasse-miettes |
| `go_memstats_lookups_total` | Nombre total de recherches de pointeurs |
| `go_memstats_mallocs_total` | Nombre total d'allocations `malloc` |
| `go_memstats_mcache_inuse_bytes` | Octets utilisés par les structures `mcache` |
| `go_memstats_mcache_sys_bytes` | Octets système alloués aux structures `mcache` |
| `go_memstats_mspan_inuse_bytes` | Octets utilisés par les structures `mspan` |
| `go_memstats_mspan_sys_bytes` | Octets système alloués aux structures `mspan` |
| `go_memstats_next_gc_bytes` | Seuil d'octets du tas déclenchant le prochain ramasse-miettes |
| `go_memstats_other_sys_bytes` | Octets utilisés par les autres allocations système Go |
| `go_memstats_stack_inuse_bytes` | Octets utilisés par l'allocateur de pile |
| `go_memstats_stack_sys_bytes` | Octets obtenus du système pour l'allocateur de pile |
| `go_memstats_sys_bytes` | Somme totale des octets obtenus du système par l'exécution Go |

### Métriques HTTP (4 métriques)

| Nom de métrique | Description |
| :--- | :--- |
| `http_request_duration_microseconds` | Latence des requêtes HTTP en microsecondes |
| `http_request_size_bytes` | Taille des requêtes HTTP en octets |
| `http_requests_total` | Nombre total de requêtes HTTP traitées |
| `http_response_size_bytes` | Taille des réponses HTTP en octets |

### Métriques Processus (6 métriques)

| Nom de métrique | Description |
| :--- | :--- |
| `process_cpu_seconds_total` | Temps CPU total utilisateur et système consommé en secondes |
| `process_max_fds` | Limite maximale de descripteurs de fichiers ouverts |
| `process_open_fds` | Nombre courant de descripteurs de fichiers ouverts |
| `process_resident_memory_bytes` | Taille de la mémoire résidente (RSS) en octets |
| `process_start_time_seconds` | Heure de démarrage du processus en secondes depuis l'époque Unix |
| `process_virtual_memory_bytes` | Taille de la mémoire virtuelle en octets |

## 3. Politiques réseau de l'opérateur (`global.networkPolicy`)

La génération automatique de politiques réseau est désactivée par défaut. Elle
s'active dans le chart `kubedb` selon le moteur CNI du cluster.

| Clé Helm | Valeurs acceptées | Défaut | Ressource générée |
| :--- | :--- | :--- | :--- |
| `global.networkPolicy.enabled` | `true` ou `false` | `false` | Active ou désactive la génération des politiques réseau |
| `global.networkPolicy.flavor` | `kubernetes` ou `cilium` | `kubernetes` | `kubernetes` génère `networking.k8s.io/v1` `NetworkPolicy`. `cilium` génère `CiliumNetworkPolicy` |

Configuration YAML équivalente :

```yaml
# Enable operator-managed network policies using standard Kubernetes or Cilium API.
global:
  networkPolicy:
    enabled: true
    flavor: kubernetes
```

## 4. Les 5 flux réseau internes obligatoires

KubeDB fonctionne sans connexion Internet tant que les images conteneur sont
hébergées dans un registre accessible au cluster (par exemple Harbor ou JFrog
Artifactory). Dans le cluster, les politiques générées (ou vos politiques
manuelles) doivent maintenir ouverts les 5 flux suivants :

| Numéro | Source | Destination | Rôle technique |
| :--- | :--- | :--- | :--- |
| 1 | Opérateur KubeDB | `kube-apiserver` | Surveillance des CRD, mise à jour des statuts et gestion des ressources Kubernetes |
| 2 | Opérateur KubeDB | Pods de base de données | Sondes de santé périodiques (`--readiness-probe-interval`, défaut `10s`) |
| 3 | Pods de base de données | `kube-apiserver` | Gestion du basculement (un pod met à jour son propre label lorsqu'il devient primaire) |
| 4 | Jobs et pods de sauvegarde | Pods de base de données et stockage objet (S3, MinIO) | Accès réseau et niveau nœud aux disques partagés, puis transfert vers le stockage objet |
| 5 | Pods de base de données | DNS du cluster (`kube-dns` / `CoreDNS`) | Résolution des noms de services, réplicas `PetSet` et endpoints TLS |

## 5. Matrice des ports opérateur et pare-feu

| Composant | Port / Protocole | Drapeau / Configuration | Usage |
| :--- | :--- | :--- | :--- |
| `kubedb-webhook-server` / Extension API Server | `8443/TCP` (HTTPS) | `--metrics-bind-address :8443` (Service `kubedb` `443 -> 8443`) | Webhooks d'admission (`Mutating` / `Validating`) et collecte `/metrics` TLS. À autoriser dans le pare-feu GKE privé entre maîtres et travailleurs |
| `kubedb-operator` (contrôleurs) | `8080/TCP` (HTTP) | `--metrics-bind-address :8080` | Point d'accès métriques des contrôleurs (`0` désactive le serveur métriques) |
| `kubedb-operator` et `kubedb-webhook-server` | `8081/TCP` (HTTP) | `--health-probe-bind-address :8081` | Sondes Kubernetes `liveness` et `readiness` des pods opérateur |
| `kube-apiserver` / nœuds GKE privés | `443/TCP`, `10250/TCP`, `8443/TCP` | Règle pare-feu GKE contrôle-vers-nœuds | Communication plan de contrôle vers webhooks sur les nœuds travailleurs |

## Sections associées

| Thème | Page |
| :--- | :--- |
| Ports MariaDB, MaxScale, Galera et politiques de suppression | [Ports, flux réseau et politiques de suppression](../architecture-specs/ports-flux-et-politiques-suppression.md) |
| Activer la supervision Prometheus de l'opérateur | [Superviser l'opérateur KubeDB avec Prometheus](../../02-guides-pratiques/exploitation/superviser-operateur-kubedb-prometheus.md) |
| Configurer les NetworkPolicies et le pare-feu GKE | [Activer les NetworkPolicies de l'opérateur et le RBAC MySQL](../../02-guides-pratiques/securite/securiser-operateur-networkpolicy-et-rbac-mysql.md) |
