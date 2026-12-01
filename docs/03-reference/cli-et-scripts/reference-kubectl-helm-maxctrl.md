# Référence CLI et options Helm (kubectl, helm, mariadb, maxctrl)

Commandes et options de référence pour administrer KubeDB MariaDB `v2026.11.15`
avec `kubectl`, `helm`, le client `mariadb` et `maxctrl`.

## 1. Ressources et commandes `kubectl`

### Noms courts et groupes API

| Ressource | Nom court / complet | Groupe API |
| :--- | :--- | :--- |
| `MariaDB` | `md`, `mariadb`, `mariadbs` | `kubedb.com/v1` |
| `MariaDBVersion` | `mdversion`, `mariadbversions` | `catalog.kubedb.com/v1alpha1` |
| `MariaDBOpsRequest` | `mdops`, `mariadbopsrequest` | `ops.kubedb.com/v1alpha1` |
| `MariaDBAutoscaler` | `mdas`, `mariadbautoscaler` | `autoscaling.kubedb.com/v1alpha1` |
| `MariaDBArchiver` | `mariadbarchiver` | `archiver.kubedb.com/v1alpha1` |
| `Branch` / `BranchWork` | `branch`, `branchwork` | `courier.kubedb.com/v1alpha1` |
| `MariaDBMigration` | `mariadbmigrations` | `courier.kubedb.com/v1alpha1` |
| `AppBinding` | `appbinding`, `appbindings` | `appcatalog.appscode.com/v1alpha1` |
| `GrafanaDashboard` | `grafanadashboards.openviz.dev` | `openviz.dev/v1alpha1` |

### Commandes d'inspection et d'attente

| Usage | Commande exacte |
| :--- | :--- |
| Lister les 15 versions du catalogue | `kubectl get mariadbversions` |
| Attendre l'état `Ready` d'une base | `kubectl -n demo wait mariadb/<name> --for=jsonpath='{.status.phase}'=Ready --timeout=15m` |
| Extraire le nom du secret auth | `kubectl -n demo get mariadb <name> -o jsonpath='{.spec.authSecret.name}{"\n"}'` |
| Décoder le mot de passe `root` | `kubectl -n demo get secret <name>-auth -o jsonpath='{.data.password}' \| base64 -d` |
| Lire l'ancien mot de passe après `RotateAuth` | `kubectl -n demo get secret <name>-auth -o go-template='{{ index .data "password.prev" }}' \| base64 -d` |
| Observer les rôles `Master`/`Slave` | `kubectl get pods -n demo -o jsonpath='{range .items[*]}{.metadata.name} {.metadata.labels.kubedb\.com/role}{"\n"}{end}'` |
| Attendre l'état `Ready` d'une `Branch` | `kubectl -n demo wait branch/<name> --for=jsonpath='{.status.phase}'=Ready --timeout=15m` |
| Vérifier la génération et le planning d'une `Branch` | `kubectl -n demo get branch <name> -o custom-columns='PHASE:.status.phase,GENERATION:.status.refreshGeneration,LAST-SUCCESS:.status.lastSuccessfulRefreshTime,NEXT-REFRESH:.status.nextRefreshTime'` |
| Lister les Jobs de post-action d'une `Branch` | `kubectl -n dev get jobs -l courier.kubedb.com/branch=<name>,courier.kubedb.com/branch-namespace=demo` |
| Inspecter la distribution multi-cluster (hub OCM) | `kubectl --context hub -n source get branchwork` et `kubectl --context hub -n target get manifestwork` |
| Vérifier le sélecteur `ServiceMonitor` | `kubectl get prometheus -n monitoring -o jsonpath='{.items[0].spec.serviceMonitorSelector}'` |
| Vérifier la synchronisation Grafana | `kubectl get grafanadashboards.openviz.dev -n kubeops \| grep -i mariadb` |
| Rediriger la console MaxScale (`8989`) | `kubectl port-forward -n demo service/<name>-mx 8989:8989` |
| Rediriger Prometheus (`9090`) | `kubectl port-forward -n monitoring prometheus-prometheus-kube-prometheus-prometheus-0 9090` |
| Rediriger Grafana (`3000 -> 80`) | `kubectl port-forward -n monitoring svc/prometheus-grafana 3000:80` |

## 2. Options `helm` clés pour KubeDB `v2026.11.15`

| Composant | Option ou commande Helm | Effet |
| :--- | :--- | :--- |
| Autoscaling stockage intégré | `--set kubedb-autoscaler.storage-metrics-server.enabled=true` | Active le serveur de métriques PVC intégré (`custom.metrics.k8s.io`) sans Prometheus externe. |
| Métriques KubeDB | `--set kubedb-metrics.enabled=true` | Crée les objets `MetricsConfiguration` requis par Panopticon et Grafana. |
| `kube-prometheus-stack` | `helm upgrade --install prometheus prometheus-community/kube-prometheus-stack --namespace monitoring --set grafana.image.tag=7.5.5` | Déploie Prometheus, Operator, Alertmanager et Grafana `7.5.5`. |
| Panopticon | `helm upgrade --install panopticon appscode/panopticon --version v2026.4.30 --namespace kubeops --create-namespace --set monitoring.enabled=true --set monitoring.agent=prometheus.io/operator --set monitoring.serviceMonitor.labels.release=prometheus --set-file license=/path/to/kubedb-license.txt` | Déploie Panopticon pour les panneaux d'état et les alertes de phase. |
| `grafana-operator` | `helm upgrade --install grafana-operator appscode/grafana-operator --version v2026.6.12 --namespace kubeops --create-namespace` | Installe le contrôleur de synchronisation des tableaux Grafana. |
| Tableaux MariaDB | `helm upgrade -i kubedb-grafana-dashboards-mariadb ./kubedb-grafana-dashboards-v2026.7.10.tgz -n kubeops --create-namespace --set grafana.name=grafana --set grafana.namespace=monitoring` | Installe les 4 CR `GrafanaDashboard` MariaDB dans une release dédiée. |
| Pilote CSI NFS (PITR) | `helm install csi-driver-nfs csi-driver-nfs/csi-driver-nfs --namespace kube-system --version v4.5.0 --set feature.enableFSGroupPolicy=true` | Active la prise en charge `fsGroup` pour les sauvegardes PITR sur NFS. |

## 3. Options du client `mariadb`

| Option | Argument | Usage |
| :--- | :--- | :--- |
| `--protocol` | `TCP` | Force une connexion réseau TCP (indispensable pour tester un Service). |
| `-h` / `--host` | `<service>.<ns>.svc` | Nom DNS du Service MariaDB ou MaxScale (`<name>-mx.<ns>`). |
| `-P` / `--port` | `3306` | Port TCP du serveur ou du proxy MaxScale. |
| `-u` / `--user` | `root` ou utilisateur dédié | Nom du compte SQL (ou `--user=$(MYSQL_USER)` dans un Job). |
| `-p` / `--password` | Mot de passe (ou prompt) | Authentification mot de passe (ou variable `MYSQL_PWD`). |
| `--database` | `<db>` | Sélectionne directement la base cible (par exemple `branchdb`). |
| `--execute` / `-e` | `<requête SQL>` | Exécute une ou plusieurs instructions SQL sans session interactive. |
| `--verbose` | Aucun | Affiche les instructions exécutées dans les journaux des post-actions. |
| `--ssl-ca` | `<chemin-ca.crt>` | Certificat CA pour valider le serveur TLS. |
| `--ssl-verify-server-cert` | Aucun | Vérifie l'identité du certificat serveur par rapport au nom d'hôte. |

## 4. Commandes d'administration `maxctrl` (MaxScale)

Exécutez `maxctrl` depuis un pod MaxScale (`kubectl exec -it -n demo
svc/<name>-mx -- maxctrl <commande>`). Identifiants par défaut de l'interface
web (`:8989`) : utilisateur `admin`, mot de passe `mariadb`.

| Commande `maxctrl` | Sortie / Effet |
| :--- | :--- |
| `maxctrl list servers` | Affiche l'adresse, le port, le nombre de connexions, l'état (`Master, Running`, `Slave, Running`, `Down`), le GTID et le moniteur (`ReplicationMonitor`). |
| `maxctrl list services` | Liste les services de routage actifs (dont `RW-Split-Router`). |
| `maxctrl list monitors` | Affiche la configuration et l'état du moniteur `ReplicationMonitor`. |
| `maxctrl show server <server-name>` | Détaille les compteurs, les paramètres et l'état de réplication d'un serveur. |

## Sections associées

| Thème | Page |
| :--- | :--- |
| Configurer l'autoscaling stockage | [Configurer l'autoscaling stockage](../../02-guides-pratiques/exploitation/configurer-autoscaling-stockage.md) |
| Gérer un basculement MaxScale ou Galera | [Runbook : basculement et reprise après sinistre](../../02-guides-pratiques/gestion-incidents/gerer-basculement-et-reprise-sinistre.md) |
| Diagnostiquer les phases et alertes | [Phases de statut, erreurs et remédiations](../codes-erreurs/matrice-phases-et-erreurs.md) |
