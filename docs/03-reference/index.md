# Référence technique

Spécifications factuelles de KubeDB MariaDB `v2026.11.15` : catalogue des CRD,
versions prises en charge, paramètres, ports réseau, commandes CLI et matrice
des statuts.

## Spécifications d'architecture

| Document | Contenu principal |
| :--- | :--- |
| [Matrice des CRD et catalogue MariaDBVersion](architecture-specs/matrice-crd-et-catalogue-versions.md) | Inventaire des CRD, 15 versions jusqu'à `12.3.2`, version `11.8.5` LTS MaxScale et topologies |
| [Ports réseau, flux et politiques de suppression](architecture-specs/ports-flux-et-politiques-suppression.md) | Ports TCP/UDP, services Kubernetes, politiques `MariaDB` et `Branch`, dimensionnement par défaut |

## Spécifications de configuration

| Document | Contenu principal |
| :--- | :--- |
| [MariaDB, MariaDBVersion et AppBinding](configuration/specification-mariadb-et-appbinding.md) | Champs `kubedb.com/v1`, `catalog.kubedb.com/v1alpha1`, `AppBinding`, `PodTemplate` et `my.cnf` |
| [MariaDBOpsRequest, MariaDBAutoscaler et Migration](configuration/specification-opsrequest-et-autoscaler.md) | 8 types d'opérations, `spec.configuration.restart`, autoscaling, `MariaDBMigration` et `Recommendation` |
| [Spécification de la CRD Branch](configuration/specification-crd-branch.md) | `courier.kubedb.com/v1alpha1` `Branch`, modes `Local` et `Initiator`/`Creator`, rafraîchissement et post-actions |
| [Sauvegarde, restauration et PITR](configuration/specification-sauvegarde-et-pitr.md) | KubeStash, `RetentionPolicy`, Stash, `MariaDBArchiver` et reprise PITR S3/NFS |
| [Supervision, Panopticon et Grafana](configuration/specification-supervision-et-grafana.md) | `spec.monitor`, Prometheus Operator, Prometheus intégré, Panopticon `v2026.4.30` et 4 tableaux Grafana |

## CLI et codes de diagnostic

| Document | Contenu principal |
| :--- | :--- |
| [Référence CLI et options Helm](cli-et-scripts/reference-kubectl-helm-maxctrl.md) | Commandes `kubectl`, options `helm`, client `mariadb` et administration `maxctrl` |
| [Phases de statut, erreurs et remédiations](codes-erreurs/matrice-phases-et-erreurs.md) | Phases `MariaDB`, `MariaDBOpsRequest`, `Branch`, `BackupSession` et liens vers les runbooks |

## Sections associées

| Thème | Page |
| :--- | :--- |
| Retourner au portail principal | [Accueil](../index.md) |
| Exécuter les procédures d'exploitation | [Guides pratiques](../02-guides-pratiques/index.md) |
| Comprendre l'architecture et les décisions | [Explications](../04-explications/index.md) |
