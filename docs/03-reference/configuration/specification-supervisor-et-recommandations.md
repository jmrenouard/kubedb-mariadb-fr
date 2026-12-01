# Spécifications Supervisor : Recommendation, MaintenanceWindow et ApprovalPolicy

Référence complète des drapeaux `kubedb-ops-manager.operator.args.*`, de la
règle proportionnelle 2/3 et des quatre CRD `supervisor.appscode.com/v1alpha1`.

## 1. Activation de Supervisor et prérequis CRD

L'activation du sous-chart `--set supervisor.enabled=true` exige l'installation
préalable des 4 CRD Supervisor (`supervisor.appscode.com/v1alpha1`) avant
l'exécution de `helm install` ou `helm upgrade`.

| Ressource (`kind`) | Portée | Manifeste CRD amont (`kubeops/supervisor`) |
| :--- | :--- | :--- |
| `ApprovalPolicy` | Espace de noms | `crds/supervisor.appscode.com_approvalpolicies.yaml` |
| `Recommendation` | Espace de noms | `crds/supervisor.appscode.com_recommendations.yaml` |
| `MaintenanceWindow` | Espace de noms | `crds/supervisor.appscode.com_maintenancewindows.yaml` |
| `ClusterMaintenanceWindow` | Cluster | `crds/supervisor.appscode.com_clustermaintenancewindows.yaml` |

## 2. Drapeaux `kubedb-ops-manager.operator.args.*` et règle 2/3

Tous les paramètres de génération des recommandations se configurent via le
chemin Helm `kubedb-ops-manager.operator.args.<drapeau>`.

| Drapeau brut (sous `kubedb-ops-manager.operator.args.*`) | Défaut | Catégorie | Description |
| :--- | :--- | :--- | :--- |
| `--recommendation-resync-period` | `1h0m0s` | Global | Fréquence de réévaluation de toutes les bases gérées par Ops-Manager |
| `--gen-rotate-tls-recommendation-before-expiry-year` | `0` | `RotateTLS` | Années d'anticipation avant expiration d'un certificat TLS |
| `--gen-rotate-tls-recommendation-before-expiry-month` | `1` | `RotateTLS` | Mois d'anticipation avant expiration d'un certificat TLS |
| `--gen-rotate-tls-recommendation-before-expiry-day` | `0` | `RotateTLS` | Jours d'anticipation avant expiration d'un certificat TLS |
| `--gen-rotate-auth-recommendation-before-expiry-year` | `0` | `RotateAuth` | Années d'anticipation avant échéance de rotation du Secret auth |
| `--gen-rotate-auth-recommendation-before-expiry-month` | `1` | `RotateAuth` | Mois d'anticipation avant échéance de rotation du Secret auth |
| `--gen-rotate-auth-recommendation-before-expiry-day` | `0` | `RotateAuth` | Jours d'anticipation avant échéance de rotation du Secret auth |
| `--enable-deadline` | `false` | Même version | Active l'application des échéances pour les mises à jour au sein de la même version |
| `--max-evaluation-period-before-deadline` | `168h0m0s` | Même version | Fenêtre d'évaluation maximale (7 jours) avant l'échéance d'une mise à jour de même version |

### Règle proportionnelle 2/3 pour durées courtes

Les trois drapeaux `before-expiry-{year,month,day}` s'additionnent pour former
un délai unique d'anticipation (1 mois par défaut). Si la durée de vie totale
d'un certificat TLS ou de `spec.authSecret.rotateAfter` est inférieure à ce
délai, l'opérateur applique une règle de repli proportionnelle :

- **Durée de vie supérieure au délai configuré :** émission de la
  recommandation lorsque le temps restant passe sous le délai cumulé (1 mois
  par défaut).
- **Durée de vie inférieure au délai configuré :** l'opérateur émet la
  recommandation après **2/3 de la durée de vie** écoulée. Un délai
  `rotateAfter: 1h` déclenche ainsi une recommandation après environ 40 minutes.

## 3. Spécification `Recommendation` (`supervisor.appscode.com/v1alpha1`)

Nom généré automatiquement par `kubedb-ops-manager` :
`<nom-base>-x-<type-base>-x-<type-recommandation>-<suffixe-aleatoire>`.

### Champs `spec`

| Champ | Type | Requis | Description |
| :--- | :--- | :--- | :--- |
| `spec.description` | `string` | Non | Motif lisible de la recommandation générée |
| `spec.target` | `TypedLocalObjectReference` | Oui | Base cible (`apiGroup: kubedb.com`, `kind`: `MySQL` ou `MariaDB`, `name`) |
| `spec.operation` | `RawExtension` | Oui | Manifeste complet de l'opération à créer (typiquement `MySQLOpsRequest` ou `MariaDBOpsRequest`) |
| `spec.recommender` | `ObjectReference` | Oui | Composant émetteur (`name: kubedb-ops-manager`) |
| `spec.deadline` | `Time` | Non | Échéance après laquelle Supervisor approuve et exécute l'opération sauf si `requireExplicitApproval: true` |
| `spec.requireExplicitApproval` | `bool` | Non | Si `true`, bloque toute approbation automatique par `ApprovalPolicy` ou par échéance |
| `spec.backoffLimit` | `int` | Non | Nombre maximal de tentatives de réexécution en cas d'échec (par exemple `5` ou `10`) |
| `spec.rules.success` | `string` (CEL) | Oui | Expression CEL évaluée sur `self.status` de l'opération créée (`self.status.phase == 'Successful'`) |
| `spec.rules.inProgress` | `string` (CEL) | Oui | Expression CEL évaluée sur `self.status` (`self.status.phase == 'Progressing'`) |
| `spec.rules.failed` | `string` (CEL) | Oui | Expression CEL évaluée sur `self.status` (`self.status.phase == 'Failed'`) |

### Champs `status` et phases du cycle de vie

| Champ `status` | Type | Valeurs / Rôle |
| :--- | :--- | :--- |
| `status.approvalStatus` | `ApprovalStatus` | `Pending`, `Approved` ou `Rejected` |
| `status.phase` | `RecommendationPhase` | `Pending`, `Waiting`, `InProgress`, `Succeeded`, `Failed`, `Skipped` |
| `status.reason` | `string` | Motif court (`WaitingForApproval`, `StartedExecutingOperation`, `SuccessfullyExecutedOperation`) |
| `status.reviewer` / `.comments` / `.reviewTimestamp` | `Subject` / `string` / `Time` | Identité, commentaire et horodatage de la décision humaine |
| `status.approvedWindow.window` | `WindowType` | Stratégie d'exécution : `Immediate`, `NextAvailable` ou `SpecificDates` |
| `status.approvedWindow.maintenanceWindow` | `TypedObjectReference` | Référence vers la `MaintenanceWindow` ou `ClusterMaintenanceWindow` retenue |
| `status.approvedWindow.dates[]` | `[]DateWindow` | Plages explicites `start`/`end` UTC utilisées avec `SpecificDates` |
| `status.parallelism` | `Parallelism` | Contrôle de concurrence : `Namespace`, `Target` ou `TargetAndNamespace` |
| `status.outdated` | `bool` | `true` si une recommandation plus récente remplace celle-ci (non exécutée) |
| `status.conditions[]` | `[]Condition` | Conditions granulaires (`SuccessfullyCreatedOperation`, `SuccessfullyExecutedOperation`) |
| `status.createdOperationRef` | `LocalObjectReference` | Nom de l'`OpsRequest` créé par Supervisor |
| `status.failedAttempt` / `.observedGeneration` | `int32` / `int64` | Compteur d'échecs et dernière génération observée |

| Phase (`status.phase`) | Signification |
| :--- | :--- |
| `Pending` | Recommandation créée, en attente d'approbation ou de fenêtre planifiée |
| `Waiting` | Recommandation approuvée, en attente de la prochaine fenêtre de maintenance autorisée |
| `InProgress` | `OpsRequest` créé et en cours d'exécution |
| `Succeeded` | Opération terminée avec succès |
| `Failed` | Opération en échec après épuisement de `spec.backoffLimit` |
| `Skipped` | Recommandation devenue obsolète (`outdated: true`) ou rejetée avant exécution |

Exemple YAML valide de `Recommendation` pour une rotation d'authentification
MariaDB :

```yaml
# Valid Recommendation generated by kubedb-ops-manager for MariaDB RotateAuth.
apiVersion: supervisor.appscode.com/v1alpha1
kind: Recommendation
metadata:
  name: md-prod-x-mariadb-x-rotate-auth-2juuee
  namespace: demo
  labels:
    app.kubernetes.io/instance: md-prod
    app.kubernetes.io/managed-by: kubedb.com
    app.kubernetes.io/type: rotate-auth
spec:
  backoffLimit: 10
  deadline: "2026-12-15T04:00:00Z"
  description: "Recommending AuthSecret rotation for md-prod"
  operation:
    apiVersion: ops.kubedb.com/v1alpha1
    kind: MariaDBOpsRequest
    metadata:
      name: rotate-auth
      namespace: demo
    spec:
      databaseRef:
        name: md-prod
      type: RotateAuth
  recommender:
    name: kubedb-ops-manager
  rules:
    failed: "has(self.status) && has(self.status.phase) && self.status.phase == 'Failed'"
    inProgress: "has(self.status) && has(self.status.phase) && self.status.phase == 'Progressing'"
    success: "has(self.status) && has(self.status.phase) && self.status.phase == 'Successful'"
  target:
    apiGroup: kubedb.com
    kind: MariaDB
    name: md-prod
```

## 4. Spécifications `MaintenanceWindow` et `ClusterMaintenanceWindow`

### Comparaison des portées et ordre de résolution

| Critère | `MaintenanceWindow` | `ClusterMaintenanceWindow` |
| :--- | :--- | :--- |
| Groupe API | `supervisor.appscode.com/v1alpha1` | `supervisor.appscode.com/v1alpha1` |
| Portée | Espace de noms (`metadata.namespace` requis) | Cluster (sans espace de noms) |
| Priorité | Prioritaire sur la fenêtre cluster | Repli global lorsqu'aucune fenêtre d'espace de noms n'existe |
| Cas d'usage | Planification par équipe ou environnement | Fenêtre par défaut unique pour l'ensemble du cluster |

Ordre de sélection appliqué par Supervisor pour chaque `Recommendation` :

1. Fenêtre explicite déclarée dans `status.approvedWindow`.
2. `MaintenanceWindow` marquée `spec.isDefault: true` dans l'espace de noms.
3. `ClusterMaintenanceWindow` marquée `spec.isDefault: true` sur le cluster.
4. En l'absence de fenêtre trouvée, la recommandation reste en phase `Pending`.

### Champs `spec` et `status` (communs aux deux ressources)

| Champ | Type | Description |
| :--- | :--- | :--- |
| `spec.isDefault` | `bool` | Définit la fenêtre par défaut (un seul défaut par espace de noms ou par cluster) |
| `spec.timezone` | `string` | `""` ou `"UTC"` (UTC), `"Local"` (fuseau local du serveur) ou fuseau IANA (par exemple `Europe/Paris`) |
| `spec.days` | `map[DayOfWeek][]TimeWindow` | Plages hebdomadaires récurrentes (`Sunday`, `Monday`, `Tuesday`, `Wednesday`, `Thursday`, `Friday`, `Saturday`) |
| `spec.days.<jour>[].start` / `.end` | `TimeOfDay` | Heures de début et de fin (par exemple `"02:00"` / `"04:00"` ou `"2:00AM"` / `"4:00AM"`) |
| `spec.dates[]` | `[]DateWindow` | Plages ponctuelles composées de `start` et `end` en horodatage UTC ISO-8601 |
| `status.status` | `ApprovalStatus` | État de la fenêtre (`Pending`, `Approved`, `Rejected`) |
| `status.observedGeneration` / `.conditions` | `int64` / `[]Condition` | Dernière génération observée et conditions appliquées |

**NOTE :** `spec.days` et `spec.dates` se combinent par un **OU logique**. Si
les deux champs restent vides, les recommandations approuvées restent en phase
`Waiting`.

Exemples YAML valides d'une fenêtre globale et d'une surcharge par espace de
noms :

```yaml
# Cluster-wide fallback maintenance window.
apiVersion: supervisor.appscode.com/v1alpha1
kind: ClusterMaintenanceWindow
metadata:
  name: cluster-default-maintenance
spec:
  isDefault: true
  timezone: UTC
  days:
    Saturday:
      - start: "00:00"
        end: "06:00"
    Sunday:
      - start: "00:00"
        end: "06:00"
---
# Namespace-scoped override window with recurring days and an explicit date range.
apiVersion: supervisor.appscode.com/v1alpha1
kind: MaintenanceWindow
metadata:
  name: prod-maintenance
  namespace: demo
spec:
  isDefault: true
  timezone: Europe/Paris
  days:
    Sunday:
      - start: "02:00"
        end: "04:00"
  dates:
    - start: "2026-12-20T01:00:00Z"
      end: "2026-12-20T05:00:00Z"
```

## 5. Spécification `ApprovalPolicy` (`supervisor.appscode.com/v1alpha1`)

**ATTENTION :** Contrairement aux autres ressources Kubernetes, `ApprovalPolicy`
déclare `maintenanceWindowRef` et `targets` directement **au niveau racine** du
manifeste, sans bloc `spec:`.

| Champ racine | Type | Requis | Description |
| :--- | :--- | :--- | :--- |
| `maintenanceWindowRef.apiGroup` | `string` | Non | Groupe API de la fenêtre (défaut `supervisor.appscode.com`) |
| `maintenanceWindowRef.kind` | `string` | Oui | `MaintenanceWindow` ou `ClusterMaintenanceWindow` |
| `maintenanceWindowRef.name` | `string` | Oui | Nom de la fenêtre de maintenance cible |
| `maintenanceWindowRef.namespace` | `string` | Si `MaintenanceWindow` | Espace de noms de la fenêtre (ignoré pour `ClusterMaintenanceWindow`) |
| `targets[].group` | `string` | Oui | Groupe API de la cible (`kubedb.com`) |
| `targets[].kind` | `string` | Oui | Type de ressource cible (`MySQL` ou `MariaDB`) |
| `targets[].operations[].group` | `string` | Non | Groupe API des opérations éligibles (`ops.kubedb.com`) |
| `targets[].operations[].kind` | `string` | Non | Type d'opération (`MySQLOpsRequest` ou `MariaDBOpsRequest`) |

Règles d'évaluation :

- Si `targets` est omis, aucune recommandation ne correspond à la politique.
- Si `operations` est omis pour une cible, toutes les opérations de cette cible
  sont éligibles à l'approbation automatique.
- Si la `Recommendation` porte `spec.requireExplicitApproval: true`, Supervisor
  ignore toute `ApprovalPolicy` et attend une validation humaine.

Exemple YAML valide couvrant `MySQL` et `MariaDB` :

```yaml
# Valid ApprovalPolicy declaring maintenanceWindowRef and targets at top level.
apiVersion: supervisor.appscode.com/v1alpha1
kind: ApprovalPolicy
metadata:
  name: mysql-mariadb-policy
  namespace: demo
maintenanceWindowRef:
  kind: MaintenanceWindow
  name: prod-maintenance
  namespace: demo
targets:
  - group: kubedb.com
    kind: MySQL
    operations:
      - group: ops.kubedb.com
        kind: MySQLOpsRequest
  - group: kubedb.com
    kind: MariaDB
    operations:
      - group: ops.kubedb.com
        kind: MariaDBOpsRequest
```

## 6. Matrice des types de recommandations

| Type | Label `app.kubernetes.io/type` | Prérequis / Déclencheur | `OpsRequest` généré | Approbation par défaut |
| :--- | :--- | :--- | :--- | :--- |
| Mise à jour de version | `version-update` (plus `kubedb.com/version-update-recommendation-type: major-minor`) | Nouvelle image même version (`enable-deadline=true`), version mineure/majeure ou correctif disponible dans le catalogue | `UpdateVersion` | `requireExplicitApproval: true` (approbation humaine obligatoire, `ApprovalPolicy` ignorée) |
| Rotation TLS | `rotate-tls` | Certificats émis par `cert-manager` `>= v1.0.0` approchant le délai `before-expiry` (ou règle 2/3) | `ReconfigureTLS` (`rotateCertificates: true`) | Automatique à l'échéance (`Immediate`) ou planifiée via `ApprovalPolicy` + fenêtre |
| Rotation authentification | `rotate-auth` | `spec.authSecret.rotateAfter` défini sur `MySQL`/`MariaDB` et seuil `before-expiry` (ou règle 2/3) atteint | `RotateAuth` | Automatique à l'échéance (`Immediate`) ou planifiée via `ApprovalPolicy` + fenêtre |

Commandes de validation ou rejet manuel sur le sous-ressource `status` :

```bash
# Approve immediately
kubectl patch recommendation <name> -n demo --type merge --subresource='status' \
  -p '{"status":{"approvalStatus":"Approved","approvedWindow":{"window":"Immediate"}}}'

# Reject recommendation
kubectl patch recommendation <name> -n demo --type merge --subresource='status' \
  -p '{"status":{"approvalStatus":"Rejected"}}'
```

## Sections associées

| Thème | Page |
| :--- | :--- |
| Activer et configurer Supervisor | [Activer Supervisor et configurer les recommandations](../../02-guides-pratiques/deploiement/configurer-supervisor-et-recommandations.md) |
| Comprendre le pipeline Ops-Manager et Supervisor | [Architecture Courier et recommandations Supervisor](../../04-explications/vue-architecture/architecture-courier-et-recommandations-operateur.md) |
