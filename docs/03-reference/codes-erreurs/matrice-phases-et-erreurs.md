# Matrice des phases de statut, erreurs et remédiations

Référence des phases de statut (`MariaDB`, `MariaDBOpsRequest`, `Branch`,
`BackupSession`) et table de diagnostic reliant chaque anomalie à son guide de
remédiation.

## 1. Phases de statut `MariaDB` (`status.phase`)

| Phase | Signification | Conditions associées |
| :--- | :--- | :--- |
| `Provisioning` | Création en cours du `PetSet`, des PVC, des Services ou attente de `waitForInitialRestore: true`. | `ProvisioningStarted=True`, `Ready=False` |
| `Ready` | Toutes les réplicas sont opérationnelles et acceptent les connexions SQL. | `ReplicaReady=True`, `AcceptingConnection=True`, `Provisioned=True`, `Ready=True` |
| `Critical` | Dégradation critique d'un ou plusieurs membres du cluster ou perte de quorum. | `Ready=False` ou `ReplicaReady=False` |
| `NotReady` | Le serveur ne répond pas aux sondes de santé (`healthChecker`). | `AcceptingConnection=False` |
| `Halted` | `spec.halted: true` actif (`PetSet` et Services supprimés, PVC et Secrets conservés). | Ressource en pause |
| `Terminating` | Suppression en cours selon `spec.deletionPolicy`. | Finaliseur `kubedb.com` en cours d'exécution |

## 2. Phases de statut `MariaDBOpsRequest` (`status.phase`)

| Phase | Signification | Conditions typiques |
| :--- | :--- | :--- |
| `Pending` | En attente de prise en charge ou de disponibilité de la base (`apply: IfReady`). | — |
| `Progressing` | Opération en cours après mise en pause de la réconciliation communautaire. | `Progressing`, `ScaleUpCluster`, `ScaleDownCluster`, `VolumeExpansion`, `PrepareCustomConfig`, `RestartPetSetPods`, `UpdateCredential`, `UpdatePetSets` |
| `Successful` | Modification terminée et base reprise en état `Ready`. | `DBReady=True`, `Successful=True` |
| `Failed` | Échec d'une étape (configuration invalide, quota insuffisant, redémarrage refusé). | `Failed=True` (consulter `status.conditions[].message`) |
| `Denied` | Requête refusée par la validation (opération non autorisée ou version incompatible). | `status=Unknown` |

## 3. Phases de statut `Branch` (`courier.kubedb.com/v1alpha1`)

| Phase | Signification | Conditions associées |
| :--- | :--- | :--- |
| `Provisioning` / `Snapshotting` | Capture des instantanés CSI source et import dans l'espace cible. | `SnapshotReady` |
| `Refreshing` | Remplacement planifié des volumes cibles pour une nouvelle `refreshGeneration`. | `status.refreshGeneration` incrémenté |
| `ActionsRunning` | Exécution séquentielle des Jobs `spec.postActions[]` après `TargetReady` et `RootPasswordReset`. | `TargetReady=True`, `PostActionsCompleted=False` |
| `Ready` | Base cible prête, mot de passe isolé (si activé) et toutes les post-actions terminées. | `SnapshotReady`, `TargetCreated`, `TargetReady`, `RootPasswordReset`, `PostActionsCompleted`, `Ready` |
| `Failed` | Échec de capture CSI, de livraison OCM (`BranchWork`), de rotation ou d'une post-action. | Inspecter `status.conditions` et les logs du conteneur `actions` |

## 4. Phases de statut KubeStash (`BackupSession` / `RestoreSession`)

| Ressource | Phase | Signification |
| :--- | :--- | :--- |
| `BackupConfiguration` | `Ready` / `Invalid` | Configuration validée et `CronJob` actif, ou erreur de référence stockage/rétention. |
| `BackupSession` / `RestoreSession` | `Pending` / `Running` | Job de sauvegarde ou restauration planifié ou en cours. |
| `BackupSession` / `RestoreSession` | `Succeeded` | Données chiffrées enregistrées ou restaurées avec succès (`integrity: true`). |
| `BackupSession` / `RestoreSession` | `Failed` | Erreur d'accès backend, mot de passe Restic invalide ou base cible introuvable. |

## 5. Matrice des erreurs, conditions et remédiations

| Symptôme / Message d'erreur | Gravité | Cause probable | Guide de remédiation |
| :--- | :--- | :--- | :--- |
| Webhook `mariadb.validators.kubedb.com` : `can't be halted. To delete, change spec.deletionPolicy` | Avertissement | `spec.deletionPolicy` vaut `DoNotTerminate`. | [Reconfigurer ou modifier la suppression](../../02-guides-pratiques/exploitation/reconfigurer-parametres-mariadb.md) |
| Webhook `mariadb.validators.kubedb.com` : `environment variable MYSQL_ROOT_PASSWORD is forbidden` | Erreur | Variable d'authentification interdite dans `podTemplate.spec.containers[].env`. | [Configurer my.cnf et PodTemplate](../../02-guides-pratiques/deploiement/configurer-my-cnf-et-pod-template.md) |
| `MariaDBOpsRequest` `Reconfigure` en `Failed` avec `removeCustomConfig: true` | Erreur | `spec.configuration.restart` fixé à `"false"` alors que la suppression exige un redémarrage (`auto` ou `"true"`). | [Reconfigurer les paramètres MariaDB](../../02-guides-pratiques/exploitation/reconfigurer-parametres-mariadb.md) |
| Pod maître `Down` dans `maxctrl list servers` ou perte de quorum `wsrep_cluster_size < 3` | Critique | Panne d'un nœud maître MaxScale (`11.8.5`) ou d'un membre Galera (`12.3.2`). | [Gérer le basculement et la reprise après sinistre](../../02-guides-pratiques/gestion-incidents/gerer-basculement-et-reprise-sinistre.md) |
| Aucune extension automatique PVC par `MariaDBAutoscaler` | Avertissement | `storage-metrics-server` inactif ou `StorageClass` avec `allowVolumeExpansion: false`. | [Configurer l'autoscaling stockage](../../02-guides-pratiques/exploitation/configurer-autoscaling-stockage.md) |
| Cible `<name>-stats` absente de Prometheus `/targets` | Avertissement | Label `ServiceMonitor` (`release: prometheus`) ou label d'espace de noms manquant. | [Configurer Prometheus et Grafana](../../02-guides-pratiques/exploitation/configurer-supervision-prometheus-grafana.md) |
| Colonne `SYNCED` absente sur `grafanadashboards.openviz.dev` | Erreur | `grafana-operator` arrêté ou erreur d'authentification dans l'`AppBinding` Grafana. | [Configurer Prometheus et Grafana](../../02-guides-pratiques/exploitation/configurer-supervision-prometheus-grafana.md) |
| `Branch` bloqué hors de `Ready` ou échec de clonage multi-cluster | Erreur | `VolumeSnapshotClass` absente, backend Ceph RBD non partagé ou `BranchWork`/`ManifestWork` en erreur. | [Créer et rafraîchir des branches MariaDB](../../02-guides-pratiques/exploitation/creer-et-rafraichir-branches-mariadb.md) |
| `Branch` bloqué en `ActionsRunning` ou `ERROR 1045 (28000)` après création | Erreur | Échec SQL dans le conteneur `actions` du Job ou utilisation du mot de passe source après `resetRootPassword: true`. | [Réinitialiser le mot de passe et exécuter les post-actions](../../02-guides-pratiques/securite/isoler-identifiants-branche-et-post-actions.md) |

## Sections associées

| Thème | Page |
| :--- | :--- |
| Exécuter le runbook de basculement | [Runbook : basculement et reprise après sinistre](../../02-guides-pratiques/gestion-incidents/gerer-basculement-et-reprise-sinistre.md) |
| Consulter les commandes de diagnostic | [Référence CLI et options Helm](../cli-et-scripts/reference-kubectl-helm-maxctrl.md) |
| Étudier le cycle de réconciliation OpsRequest | [Réconciliation des OpsRequest Jour-2](../../04-explications/analyses-internes/reconciliation-day2-opsrequest.md) |
