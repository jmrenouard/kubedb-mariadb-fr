# Guides pratiques et runbooks

Cette section regroupe les 35 procédures opérationnelles pour installer,
exploiter, sécuriser et dépanner l'opérateur KubeDB (`v2026.11.15`) ainsi
que ses moteurs MySQL et MariaDB.

## Déploiement

| Guide pratique | Cas d'usage couvert |
| :--- | :--- |
| [Installer l'opérateur KubeDB (Helm 3 ou YAML)](deploiement/installer-operateur-kubedb-helm.md) | Chart OCI `v2026.11.15`, `featureGates` MySQL/MariaDB, licence et `kubectl dba` |
| [Installer l'opérateur KubeDB en air-gapped](deploiement/installer-operateur-kubedb-air-gapped.md) | Miroir d'images, `global.registryFQDN`, `proxies.*` et registre privé MySQL |
| [Déployer KubeDB avec ArgoCD, FluxCD ou OpenShift](deploiement/installer-operateur-kubedb-gitops-openshift.md) | Rollout ArgoCD en 3 étapes, `HelmRelease` FluxCD et options OpenShift |
| [Configurer KubeDB Courier (branchement et migration)](deploiement/configurer-courier-branching-et-migration.md) | Sous-chart Courier, Ceph RBD CSI, OCM multi-cluster et migration CDC |
| [Activer Supervisor et les recommandations](deploiement/configurer-supervisor-et-recommandations.md) | CRD Supervisor, `ApprovalPolicy`, `MaintenanceWindow` et recommandations |
| [Déployer un cluster MariaDB Galera](deploiement/deployer-cluster-galera.md) | Déploiement Galera multi-primaire 3 nœuds en MariaDB `12.3.2` |
| [Déployer un cluster de réplication avec MaxScale](deploiement/deployer-replication-avec-maxscale.md) | Topologie `MariaDBReplication` + MaxScale sur `11.8.5` LTS |
| [Déployer un cluster Galera distribué multi-cluster](deploiement/deployer-cluster-galera-distribue.md) | Orchestration OCM, KubeSlice et `PlacementPolicy` sur `12.3.2` |
| [Configurer my.cnf et PodTemplate personnalisés](deploiement/configurer-my-cnf-et-pod-template.md) | Secret `my.cnf`, options `spec.configuration` et `spec.podTemplate` |
| [Initialiser MariaDB par scripts SQL ou Git](deploiement/initialiser-mariadb-script-et-git-sync.md) | Amorçage par ConfigMap, Secret ou dépôt Git `git-sync` |
| [Déployer MariaDB depuis un registre privé](deploiement/deployer-depuis-registre-prive.md) | Miroir d'images, `imagePullSecrets` et `MariaDBVersion` privé |
| [Gérer les déploiements MariaDB avec GitOps](deploiement/deployer-avec-gitops.md) | Déploiement et mises à jour via `gitops.kubedb.com/v1alpha1` |
| [Migrer une base MariaDB avec MariaDBMigration](deploiement/migrer-base-mariadb.md) | Migration snapshot et streaming CDC via Courier |

## Exploitation

| Guide pratique | Cas d'usage couvert |
| :--- | :--- |
| [Mettre à jour l'opérateur et renouveler la licence](exploitation/mettre-a-jour-et-renouveler-licence-operateur.md) | Pré-application CRD, `helm upgrade` `v2026.11.15` et rotation de licence à chaud |
| [Désinstaller l'opérateur KubeDB et kubectl-dba](exploitation/desinstaller-operateur-kubedb.md) | Suppression Helm 3 ou YAML, garde-fou CRD et retrait du plugin `kubectl-dba` |
| [Superviser l'opérateur KubeDB avec Prometheus](exploitation/superviser-operateur-kubedb-prometheus.md) | Collecte `:8443/metrics` avec Prometheus intégré ou Prometheus Operator |
| [Mettre à l'échelle horizontalement](exploitation/mettre-a-lechelle-horizontalement.md) | `HorizontalScaling` sur Galera `12.3.2`, MaxScale et multi-cluster |
| [Mettre à l'échelle verticalement](exploitation/mettre-a-lechelle-verticalement.md) | `VerticalScaling` CPU/mémoire (`Restart` ou `InPlace`) |
| [Étendre les volumes de stockage](exploitation/etendre-volumes-stockage.md) | `VolumeExpansion` en ligne ou hors ligne sur MariaDB et MaxScale |
| [Mettre à jour la version vers 12.3.2](exploitation/mettre-a-jour-version-mariadb.md) | Montée de version `UpdateVersion` de `11.8.5` vers `12.3.2` |
| [Reconfigurer les paramètres MariaDB](exploitation/reconfigurer-parametres-mariadb.md) | `Reconfigure`, `applyConfig`, `removeCustomConfig` et `restart` |
| [Redémarrer un cluster MariaDB](exploitation/redemarrer-cluster-mariadb.md) | Redémarrage glissant contrôlé via `MariaDBOpsRequest` `Restart` |
| [Configurer l'autoscaling calcul et recommandations](exploitation/configurer-autoscaling-calcul.md) | `MariaDBAutoscaler` CPU/mémoire et validation des `Recommendation` |
| [Configurer l'autoscaling stockage intégré](exploitation/configurer-autoscaling-stockage.md) | Autoscaling PVC via `storage-metrics-server` (`custom.metrics.k8s.io`) |
| [Sauvegarder et restaurer avec KubeStash](exploitation/sauvegarder-et-restaurer-kubestash.md) | Sauvegarde logique, auto-backup et sauvegarde applicative |
| [Sauvegarder et restaurer avec Stash](exploitation/sauvegarder-et-restaurer-stash.md) | Sauvegarde logique Stash autonome, cluster et auto-backup |
| [Configurer l'archivage continu et la reprise PITR](exploitation/configurer-pitr-s3-et-nfs.md) | `MariaDBArchiver` et reprise `recoveryTimestamp` sur S3 ou NFS |
| [Configurer Prometheus et Grafana](exploitation/configurer-supervision-prometheus-grafana.md) | Prometheus Operator, Prometheus intégré, Panopticon et Grafana |
| [Créer et rafraîchir des branches MariaDB](exploitation/creer-et-rafraichir-branches-mariadb.md) | Branches Courier locales, multi-cluster, planifiées et options |

## Gestion des incidents

| Runbook | Cas d'usage couvert |
| :--- | :--- |
| [Gérer le basculement et la reprise après sinistre](gestion-incidents/gerer-basculement-et-reprise-sinistre.md) | Bascule primaire MaxScale (`11.8.5` LTS) et reprise quorum Galera |

## Sécurité

| Guide pratique | Cas d'usage couvert |
| :--- | :--- |
| [Activer NetworkPolicies et RBAC personnalisé MySQL](securite/securiser-operateur-networkpolicy-et-rbac-mysql.md) | `global.networkPolicy` (`kubernetes`/`cilium`), pare-feu GKE, RBAC et `SYS_NICE` |
| [Configurer le chiffrement TLS/SSL](securite/configurer-chiffrement-tls.md) | `cert-manager`, `Issuer`/`ClusterIssuer` et `requireSSL` |
| [Ajouter, renouveler ou supprimer TLS](securite/reconfigurer-et-renouveler-tls.md) | `ReconfigureTLS`, rotation des certificats et changement d'émetteur |
| [Renouveler les secrets et appliquer un RBAC](securite/renouveler-auth-et-rbac-personnalise.md) | `RotateAuth` et `ServiceAccount`, `Role` et `RoleBinding` dédiés |
| [Isoler les accès et post-actions de branche](securite/isoler-identifiants-branche-et-post-actions.md) | `resetRootPassword: true` et Jobs `postActions` d'anonymisation PII |

## Sections associées

- [Accueil de la documentation](../index.md)
- [Tutoriels](../01-tutoriels/index.md)
- [Référence technique](../03-reference/index.md)
- [Architecture et explications](../04-explications/index.md)
