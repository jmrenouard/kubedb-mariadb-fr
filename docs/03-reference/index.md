# Référence technique

Spécifications factuelles de l'opérateur KubeDB (`v2026.11.15`), de MySQL
(`v0.62.0`) et de MariaDB (`v0.53.0`). Les 16 fiches couvrent les
sous-charts, valeurs Helm, CRD, métriques, CLI et erreurs.

## Spécifications d'architecture

| Document | Contenu principal |
| :--- | :--- |
| [Matrice de compatibilité et sous-charts opérateur](architecture-specs/matrice-compatibilite-et-sous-charts-operateur.md) | Prérequis Kubernetes `>= 1.26.0`, 16 sous-charts, matrice MySQL/MariaDB et catalogue `MySQLVersion` |
| [Matrice des CRD et catalogue MariaDBVersion](architecture-specs/matrice-crd-et-catalogue-versions.md) | Inventaire des CRD, 15 versions jusqu'à `12.3.2`, version `11.8.5` LTS MaxScale et topologies |
| [Ports réseau, flux et politiques de suppression](architecture-specs/ports-flux-et-politiques-suppression.md) | Ports TCP/UDP, services Kubernetes, politiques `MariaDB` et `Branch`, dimensionnement par défaut |

## Spécifications de configuration

| Document | Contenu principal |
| :--- | :--- |
| [Valeurs Helm, Feature Gates et air-gapped](configuration/valeurs-helm-et-feature-gates-operateur.md) | Options `global.*`, `featureGates`, 9 proxies air-gapped, Courier OCM, OpenShift et `ace-user-roles` |
| [Spécifications CRD MySQL et MySQLDatabase](configuration/specification-operateur-mysql-et-schema.md) | Schémas `MySQL`, `MySQLVersion`, `AppBinding`, `MySQLOpsRequest`, `MySQLAutoscaler`, `MySQLDatabase` et `MySQLMigration` |
| [Spécifications Supervisor et recommandations](configuration/specification-supervisor-et-recommandations.md) | Drapeaux `kubedb-ops-manager`, règle 2/3, `Recommendation`, `MaintenanceWindow`, `ClusterMaintenanceWindow` et `ApprovalPolicy` |
| [Métriques opérateur (:8443) et flux réseau](configuration/metriques-et-securite-reseau-operateur.md) | Options `monitoring.*`, 42 métriques `:8443/metrics`, `global.networkPolicy` (`kubernetes`/`cilium`) et 5 flux internes |
| [MariaDB, MariaDBVersion et AppBinding](configuration/specification-mariadb-et-appbinding.md) | Champs `kubedb.com/v1`, `catalog.kubedb.com/v1alpha1`, `AppBinding`, `PodTemplate` et `my.cnf` |
| [MariaDBOpsRequest, MariaDBAutoscaler et Migration](configuration/specification-opsrequest-et-autoscaler.md) | 8 types d'opérations, `spec.configuration.restart`, autoscaling, `MariaDBMigration` et `Recommendation` |
| [Spécification de la CRD Branch](configuration/specification-crd-branch.md) | `courier.kubedb.com/v1alpha1` `Branch`, modes `Local` et `Initiator`/`Creator`, rafraîchissement et post-actions |
| [Sauvegarde, restauration et PITR](configuration/specification-sauvegarde-et-pitr.md) | KubeStash, `RetentionPolicy`, Stash, `MariaDBArchiver` et reprise PITR S3/NFS |
| [Supervision, Panopticon et Grafana](configuration/specification-supervision-et-grafana.md) | `spec.monitor`, Prometheus Operator, Prometheus intégré, Panopticon `v2026.4.30` et 4 tableaux Grafana |

## CLI et codes de diagnostic

| Document | Contenu principal |
| :--- | :--- |
| [Référence CLI opérateur, webhook et kubectl-dba](cli-et-scripts/reference-operateur-webhook-et-kubectl-dba.md) | Drapeaux `kubedb-operator`, `kubedb-webhook-server` et commandes `kubectl-dba` `v0.69.0` (MySQL et MariaDB) |
| [Référence CLI et options Helm](cli-et-scripts/reference-kubectl-helm-maxctrl.md) | Commandes `kubectl`, options `helm`, client `mariadb` et administration `maxctrl` |
| [Dépannage installation, webhooks et licences](codes-erreurs/depannage-installation-operateur.md) | Erreurs GKE/RBAC, CRD `unknown field`, ArgoCD `OutOfSync`, air-gapped, licences, `SYS_NICE` et `Branch` |
| [Phases de statut, erreurs et remédiations](codes-erreurs/matrice-phases-et-erreurs.md) | Phases `MariaDB`, `MariaDBOpsRequest`, `Branch`, `BackupSession` et liens vers les runbooks |

## Sections associées

| Thème | Page |
| :--- | :--- |
| Retourner au portail principal | [Accueil](../index.md) |
| Exécuter les procédures d'exploitation | [Guides pratiques](../02-guides-pratiques/index.md) |
| Comprendre l'architecture et les décisions | [Explications](../04-explications/index.md) |
