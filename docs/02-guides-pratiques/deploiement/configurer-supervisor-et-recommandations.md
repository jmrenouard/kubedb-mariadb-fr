# Activer Supervisor et configurer les recommandations de maintenance

Cette procédure active Supervisor dans KubeDB `v2026.11.15` et règle les délais
d'Ops-Manager.
Elle configure aussi les fenêtres et approbations pour MySQL et MariaDB.

## Prérequis

- Disposez d'un cluster Kubernetes `>= 1.26.0` avec `kubectl`, `jq` et Helm 3.
- Installez KubeDB `v2026.11.15` avec `kubedb-ops-manager` actif.
- Pour les recommandations `RotateTLS`, installez `cert-manager` `>= v1.0.0`.
- Pour les recommandations `RotateAuth`, définissez
  `spec.authSecret.rotateAfter` sur la base MySQL ou MariaDB cible.
- Créez un espace de noms de travail (par exemple `demo`).

## Consignes de sécurité

**ATTENTION :** Appliquez toujours les quatre CRD Supervisor avant d'exécuter
`helm upgrade --install` avec `supervisor.enabled=true`.
Des CRD absents ou anciens causent des erreurs `unknown field`.

**ATTENTION :** Définissez `maintenanceWindowRef` et `targets` à la racine du
manifeste `ApprovalPolicy`, jamais sous `spec:`.
Un placement sous `spec:` empêche toute correspondance de la politique.

**ATTENTION :** Planifiez une fenêtre de maintenance avant `spec.deadline` pour
`RotateTLS` et `RotateAuth`.
Si l'échéance expire avant la fenêtre, Supervisor exécute la rotation
immédiatement.

## Étapes

### Appliquer les quatre CRD Supervisor

1. Appliquez les quatre CRD `supervisor.appscode.com` avant toute commande
   Helm :

    ```bash
    kubectl apply -f https://raw.githubusercontent.com/kubeops/supervisor/refs/heads/master/crds/supervisor.appscode.com_approvalpolicies.yaml
    kubectl apply -f https://raw.githubusercontent.com/kubeops/supervisor/refs/heads/master/crds/supervisor.appscode.com_recommendations.yaml
    kubectl apply -f https://raw.githubusercontent.com/kubeops/supervisor/refs/heads/master/crds/supervisor.appscode.com_maintenancewindows.yaml
    kubectl apply -f https://raw.githubusercontent.com/kubeops/supervisor/refs/heads/master/crds/supervisor.appscode.com_clustermaintenancewindows.yaml
    ```

2. Créez l'espace de noms `demo` si nécessaire :

    ```bash
    kubectl create namespace demo
    ```

### Activer Supervisor et régler les arguments Ops-Manager

1. Activez le sous-chart `supervisor` et réglez les délais de génération dans
   `kubedb-ops-manager.operator.args.*` :

    ```bash
    helm upgrade --install kubedb oci://ghcr.io/appscode-charts/kubedb \
      --version v2026.11.15 \
      --namespace kubedb \
      --reuse-values \
      --set supervisor.enabled=true \
      --set kubedb-ops-manager.operator.args.recommendation-resync-period=30m \
      --set kubedb-ops-manager.operator.args.gen-rotate-tls-recommendation-before-expiry-year=0 \
      --set kubedb-ops-manager.operator.args.gen-rotate-tls-recommendation-before-expiry-month=2 \
      --set kubedb-ops-manager.operator.args.gen-rotate-tls-recommendation-before-expiry-day=0 \
      --set kubedb-ops-manager.operator.args.gen-rotate-auth-recommendation-before-expiry-year=0 \
      --set kubedb-ops-manager.operator.args.gen-rotate-auth-recommendation-before-expiry-month=1 \
      --set kubedb-ops-manager.operator.args.gen-rotate-auth-recommendation-before-expiry-day=15 \
      --set kubedb-ops-manager.operator.args.enable-deadline=true \
      --set kubedb-ops-manager.operator.args.max-evaluation-period-before-deadline=168h0m0s \
      --wait --burst-limit=10000
    ```

    **NOTE :** Par défaut, `recommendation-resync-period` est `1h0m0s`, le
    délai `before-expiry-*` est d'un mois (`year=0`, `month=1`, `day=0`) et
    `enable-deadline` est `false`.

    **NOTE :** Si la durée de vie est inférieure au délai configuré, Ops-Manager
    émet la recommandation après 2/3 de vie.

### Créer les fenêtres de maintenance

1. Créez une fenêtre par défaut pour tout le cluster dans
   `cluster-maintenance-window.yaml` et appliquez-la :

    ```yaml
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
    ```

    ```bash
    kubectl apply -f cluster-maintenance-window.yaml
    ```

    **NOTE :** Gardez un seul `ClusterMaintenanceWindow` avec
    `spec.isDefault: true` par cluster.

2. Pour surcharger ce défaut dans `demo`, créez un `MaintenanceWindow` dans
   `maintenance-window.yaml` et appliquez-le :

    ```yaml
    apiVersion: supervisor.appscode.com/v1alpha1
    kind: MaintenanceWindow
    metadata:
      name: db-maintenance
      namespace: demo
    spec:
      isDefault: true
      timezone: UTC
      days:
        Saturday:
          - start: "02:00"
            end: "04:00"
        Sunday:
          - start: "02:00"
            end: "04:00"
      dates:
        - start: "2026-12-06T02:00:00Z"
          end: "2026-12-06T04:00:00Z"
    ```

    ```bash
    kubectl apply -f maintenance-window.yaml
    ```

    **NOTE :** `spec.days` et `spec.dates` se combinent avec un OU logique.
    Un `MaintenanceWindow` d'espace de noms prime toujours sur le défaut
    cluster.

### Configurer une ApprovalPolicy pour MySQL et MariaDB

1. Enregistrez `approval-policy-sql.yaml` pour approuver automatiquement les
   rotations `MySQL` et `MariaDB` dans `db-maintenance` :

    ```yaml
    apiVersion: supervisor.appscode.com/v1alpha1
    kind: ApprovalPolicy
    metadata:
      name: sql-rotation-policy
      namespace: demo
    maintenanceWindowRef:
      kind: MaintenanceWindow
      name: db-maintenance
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

2. Appliquez la politique d'approbation dans `demo` :

    ```bash
    kubectl apply -f approval-policy-sql.yaml
    ```

    **NOTE :** `ApprovalPolicy` ignore toute recommandation dotée de
    `spec.requireExplicitApproval: true`, comme les mises à jour de version.

### Approuver ou rejeter les recommandations générées

1. Listez les recommandations générées dans `demo` pour `update-version`,
   `rotate-tls` et `rotate-auth` :

    ```bash
    kubectl get recommendation -n demo
    ```

    **NOTE :** Le nom suit le motif
    `<DB-name>-x-<DB-type>-x-<recommendation-type>-<suffix>`.

2. Examinez le manifeste d'une recommandation avant décision :

    ```bash
    kubectl get recommendation -n demo <recommendation-name> -o yaml
    ```

3. Pour approuver immédiatement une mise à jour de version (`UpdateVersion`),
   patchez le sous-ressource `status` :

    ```bash
    kubectl patch recommendation <recommendation-name> \
      -n demo \
      --type merge \
      --subresource='status' \
      -p '{"status":{"approvalStatus":"Approved","approvedWindow":{"window":"Immediate"}}}'
    ```

    **NOTE :** Les recommandations `RotateTLS` (`ReconfigureTLS`) et
    `RotateAuth` (`RotateAuth`) ne définissent pas `requireExplicitApproval`.
    Supervisor les approuve automatiquement selon la politique ou à
    `spec.deadline`.

4. Pour bloquer une recommandation `UpdateVersion`, `RotateTLS` ou
   `RotateAuth`, passez `approvalStatus` à `Rejected` :

    ```bash
    kubectl patch recommendation <recommendation-name> \
      -n demo \
      --type merge \
      --subresource='status' \
      -p '{"status":{"approvalStatus":"Rejected"}}'
    ```

## Vérification

1. Vérifiez que les quatre CRD Supervisor et le contrôleur `supervisor` sont
   actifs :

    ```bash
    kubectl get crd | grep supervisor.appscode.com
    kubectl get pods -n kubedb -l "app.kubernetes.io/instance=kubedb"
    ```

2. Vérifiez les fenêtres de maintenance et la politique d'approbation :

    ```bash
    kubectl get clustermaintenancewindow,maintenancewindow,approvalpolicy -n demo
    ```

3. Après approbation, vérifiez que la recommandation passe à `Succeeded` et que
   l'`OpsRequest` affiche `Successful` :

    ```bash
    kubectl get recommendation <recommendation-name> -n demo -o json | jq '.status'
    kubectl get mysqlopsrequest,mariadbopsrequest -n demo
    ```

## Retour arrière

1. Supprimez la politique d'approbation et les fenêtres de maintenance :

    ```bash
    kubectl delete approvalpolicy -n demo sql-rotation-policy --ignore-not-found
    kubectl delete maintenancewindow -n demo db-maintenance --ignore-not-found
    kubectl delete clustermaintenancewindow cluster-default-maintenance \
      --ignore-not-found
    ```

2. Désactivez Supervisor et rétablissez les valeurs par défaut d'Ops-Manager :

    ```bash
    helm upgrade kubedb oci://ghcr.io/appscode-charts/kubedb \
      --version v2026.11.15 \
      --namespace kubedb \
      --reuse-values \
      --set supervisor.enabled=false \
      --set kubedb-ops-manager.operator.args.enable-deadline=false \
      --wait --burst-limit=10000
    ```

## Voir aussi

- [Configurer l'autoscaling de calcul MariaDB](../exploitation/configurer-autoscaling-calcul.md)
- [Spécifications Supervisor et recommandations](../../03-reference/configuration/specification-supervisor-et-recommandations.md)
- [Architecture opérateur de Courier et Supervisor](../../04-explications/vue-architecture/architecture-courier-et-recommandations-operateur.md)
