# Déployer l'opérateur KubeDB avec ArgoCD, FluxCD ou OpenShift

Cette procédure déploie l'opérateur KubeDB `v2026.11.15` (MySQL et MariaDB)
avec ArgoCD, FluxCD ou Red Hat OpenShift.

## Prérequis

- Disposez d'un cluster Kubernetes `>= 1.26.0` ou d'un cluster OpenShift.
- Installez ArgoCD dans `argocd` pour la méthode ArgoCD.
- Installez FluxCD avec le Helm Controller dans `flux-system` pour la méthode
  FluxCD.
- Installez `helm` 3, `kubectl` ou `oc` avec les droits `cluster-admin`.
- Préparez un fichier `license.txt` ou un jeton en ligne `license-proxyserver`.

## Consignes de sécurité

**ATTENTION :** Ne commitez jamais votre jeton `platform.token` ni votre
fichier `license.txt` en clair dans un dépôt Git.
Utilisez un Secret chiffré ou un coffre externe pour les secrets GitOps.

**ATTENTION :** Gardez le bloc `ignoreDifferences` dans l'application ArgoCD
`kubedb`.
Sans ce bloc, ArgoCD écrase les certificats TLS des webhooks et bloque les
admissions.

## Étapes

### Déployer avec ArgoCD (3 Applications ordonnées)

1. Créez l'application `ace-user-roles` (`v2026.2.16`) en premier pour
   installer les rôles cluster requis dans `kubeops` :

    ```yaml
    apiVersion: argoproj.io/v1alpha1
    kind: Application
    metadata:
      name: ace-user-roles
      namespace: argocd
    spec:
      destination:
        namespace: kubeops
        server: https://kubernetes.default.svc
      project: default
      source:
        chart: ace-user-roles
        helm:
          values: |
            enableClusterRoles:
              ace: false
              appcatalog: true
              catalog: false
              cert-manager: false
              kubedb: true
              kubedb-ui: false
              kubestash: true
              kubevault: true
              license-proxyserver: true
              metrics: true
              prometheus: false
              secrets-store: false
              stash: true
              virtual-secrets: false
            annotations:
              "helm.sh/hook": null
              "helm.sh/hook-delete-policy": null
        repoURL: ghcr.io/appscode-charts
        targetRevision: v2026.2.16
      syncPolicy:
        automated: {}
        syncOptions:
          - CreateNamespace=true
    ```

    ```bash
    kubectl apply -f argocd-ace-user-roles.yaml
    ```

    **NOTE :** Des manifestes ArgoCD complets pour toute la pile AppsCode
    existent dans le dépôt `appscode/gitops`.

2. Attendez que `ace-user-roles` passe à `Synced` et `Healthy`.

3. Créez l'application `license-proxyserver` (`v2026.2.16`) avec votre jeton et
   les règles `ignoreDifferences` :

    ```yaml
    apiVersion: argoproj.io/v1alpha1
    kind: Application
    metadata:
      name: license-proxyserver
      namespace: argocd
    spec:
      project: default
      source:
        chart: license-proxyserver
        repoURL: ghcr.io/appscode-charts
        targetRevision: v2026.2.16
        helm:
          values: |
            platform:
              baseURL: https://appscode.com
              token: "<your-license-proxyserver-token>"
      destination:
        server: "https://kubernetes.default.svc"
        namespace: kubeops
      syncPolicy:
        automated: {}
        syncOptions:
          - CreateNamespace=true
      ignoreDifferences:
        - jsonPointers:
            - /data
          kind: Secret
          name: license-proxyserver-apiserver-cert
          namespace: kubeops
        - group: apiregistration.k8s.io
          kind: APIService
          name: v1alpha1.proxyserver.licenses.appscode.com
          jsonPointers:
            - /spec/caBundle
    ```

    ```bash
    kubectl apply -f argocd-license-proxyserver.yaml
    ```

4. Attendez que `license-proxyserver` passe à `Synced` et `Healthy`.

5. Créez l'application `kubedb` (`v2026.11.15`) avec `ace-user-roles.enabled:
   false`, les moteurs `MySQL` et `MariaDB` seuls actifs et les règles
   `ignoreDifferences` :

    ```yaml
    apiVersion: argoproj.io/v1alpha1
    kind: Application
    metadata:
      name: kubedb
      namespace: argocd
    spec:
      project: default
      source:
        chart: kubedb
        repoURL: ghcr.io/appscode-charts
        targetRevision: v2026.11.15
        helm:
          values: |
            ace-user-roles:
              enabled: false
            global:
              featureGates:
                Elasticsearch: false
                Kafka: false
                MariaDB: true
                MongoDB: false
                MySQL: true
                Postgres: false
                Redis: false
      destination:
        server: "https://kubernetes.default.svc"
        namespace: kubedb
      syncPolicy:
        automated: {}
        syncOptions:
          - CreateNamespace=true
      ignoreDifferences:
        - jsonPointers:
            - /data
          kind: Secret
          name: kubedb-kubedb-webhook-server-cert
          namespace: kubedb
        - jsonPointers:
            - /data
          kind: Secret
          name: kubedb-petset-cert
          namespace: kubedb
        - jsonPointers:
            - /data
          kind: Secret
          name: kubedb-sidekick-cert
          namespace: kubedb
        - group: admissionregistration.k8s.io
          kind: MutatingWebhookConfiguration
          name: mutators.petset.appscode.com
          jqPathExpressions:
            - .webhooks[].clientConfig.caBundle
        - group: admissionregistration.k8s.io
          kind: MutatingWebhookConfiguration
          name: mutators.kubedb.com
          jqPathExpressions:
            - .webhooks[].clientConfig.caBundle
        - group: admissionregistration.k8s.io
          kind: MutatingWebhookConfiguration
          name: mutators.autoscaling.kubedb.com
          jqPathExpressions:
            - .webhooks[].clientConfig.caBundle
        - group: admissionregistration.k8s.io
          kind: MutatingWebhookConfiguration
          name: mutators.elasticsearch.kubedb.com
          jqPathExpressions:
            - .webhooks[].clientConfig.caBundle
        - group: admissionregistration.k8s.io
          kind: MutatingWebhookConfiguration
          name: mutators.schema.kubedb.com
          jqPathExpressions:
            - .webhooks[].clientConfig.caBundle
        - group: admissionregistration.k8s.io
          kind: ValidatingWebhookConfiguration
          name: validators.autoscaling.kubedb.com
          jqPathExpressions:
            - .webhooks[].clientConfig.caBundle
        - group: admissionregistration.k8s.io
          kind: ValidatingWebhookConfiguration
          name: validators.elasticsearch.kubedb.com
          jqPathExpressions:
            - .webhooks[].clientConfig.caBundle
        - group: admissionregistration.k8s.io
          kind: ValidatingWebhookConfiguration
          name: validators.kubedb.com
          jqPathExpressions:
            - .webhooks[].clientConfig.caBundle
        - group: admissionregistration.k8s.io
          kind: ValidatingWebhookConfiguration
          name: validators.ops.kubedb.com
          jqPathExpressions:
            - .webhooks[].clientConfig.caBundle
        - group: admissionregistration.k8s.io
          kind: ValidatingWebhookConfiguration
          name: validators.petset.appscode.com
          jqPathExpressions:
            - .webhooks[].clientConfig.caBundle
        - group: admissionregistration.k8s.io
          kind: ValidatingWebhookConfiguration
          name: validators.schema.kubedb.com
          jqPathExpressions:
            - .webhooks[].clientConfig.caBundle
        - group: apps
          kind: StatefulSet
          name: kubedb-kubedb-autoscaler
          namespace: kubedb
          jsonPointers:
            - /spec/template/metadata/annotations/reload
        - group: apps
          kind: StatefulSet
          name: kubedb-kubedb-ops-manager
          namespace: kubedb
          jsonPointers:
            - /spec/template/metadata/annotations/reload
        - group: apps
          kind: StatefulSet
          name: kubedb-kubedb-provisioner
          namespace: kubedb
          jsonPointers:
            - /spec/template/metadata/annotations/reload
        - group: apps
          kind: Deployment
          name: kubedb-kubedb-webhook-server
          namespace: kubedb
          jsonPointers:
            - /spec/template/metadata/annotations/reload
        - group: apps
          kind: Deployment
          name: kubedb-petset
          namespace: kubedb
          jsonPointers:
            - /spec/template/metadata/annotations/reload
        - group: apps
          kind: Deployment
          name: kubedb-sidekick
          namespace: kubedb
          jsonPointers:
            - /spec/template/metadata/annotations/reload
    ```

    ```bash
    kubectl apply -f argocd-kubedb.yaml
    ```

### Déployer avec FluxCD (OCI HelmRepository et HelmRelease)

1. Créez le `HelmRepository` OCI `appscode-charts` dans `flux-system` :

    ```yaml
    apiVersion: source.toolkit.fluxcd.io/v1
    kind: HelmRepository
    metadata:
      name: appscode-charts
      namespace: flux-system
    spec:
      type: oci
      interval: 12h
      url: oci://ghcr.io/appscode-charts
    ```

    ```bash
    kubectl apply -f flux-helmrepository.yaml
    ```

2. Pour utiliser un fichier de licence local, créez l'espace de noms `kubedb`
   et le Secret `kubedb-license` :

    ```bash
    kubectl create namespace kubedb
    kubectl create secret generic kubedb-license \
      --from-file=license=/path/to/the/license.txt \
      -n kubedb
    ```

3. Appliquez le `HelmRelease` `kubedb` (`helm.toolkit.fluxcd.io/v2`) avec
   `crds: CreateReplace` et les moteurs `MySQL` et `MariaDB` :

    ```yaml
    apiVersion: helm.toolkit.fluxcd.io/v2
    kind: HelmRelease
    metadata:
      name: kubedb
      namespace: kubedb
    spec:
      interval: 1h
      chart:
        spec:
          chart: kubedb
          version: v2026.11.15
          sourceRef:
            kind: HelmRepository
            name: appscode-charts
            namespace: flux-system
      install:
        createNamespace: true
        crds: CreateReplace
      upgrade:
        crds: CreateReplace
      valuesFrom:
        - kind: Secret
          name: kubedb-license
          valuesKey: license
          targetPath: global.license
      values:
        global:
          featureGates:
            Elasticsearch: false
            Kafka: false
            MariaDB: true
            MongoDB: false
            MySQL: true
            Postgres: false
            Redis: false
    ```

    ```bash
    kubectl apply -f flux-kubedb-helmrelease.yaml
    ```

    **NOTE :** Pour un registre privé à certificat auto-signé, ajoutez
    `global.insecureRegistries` sous `spec.values`.

4. Pour remplacer le Secret `kubedb-license` par `license-proxyserver`, créez
   le Secret `ace-licenseserver-cred` dans `kubeops` :

    ```bash
    cat > license-proxyserver.yaml <<'EOF'
    platform:
      baseURL: https://appscode.com
      token: "<your-license-proxyserver-token>"
    EOF

    kubectl create namespace kubeops
    kubectl create secret generic ace-licenseserver-cred \
      --from-file=license-proxyserver.yaml \
      -n kubeops
    ```

5. Appliquez le `HelmRelease` `license-proxyserver` (`v2026.2.16`), puis
   retirez le bloc `valuesFrom` du `HelmRelease` `kubedb` :

    ```yaml
    apiVersion: helm.toolkit.fluxcd.io/v2
    kind: HelmRelease
    metadata:
      name: license-proxyserver
      namespace: kubeops
    spec:
      interval: 5m
      chart:
        spec:
          chart: license-proxyserver
          version: v2026.2.16
          sourceRef:
            kind: HelmRepository
            name: appscode-charts
            namespace: flux-system
      install:
        createNamespace: true
        crds: CreateReplace
      upgrade:
        crds: CreateReplace
      values:
        registryFQDN: ghcr.io
      valuesFrom:
        - kind: Secret
          name: ace-licenseserver-cred
          valuesKey: license-proxyserver.yaml
          optional: true
    ```

    ```bash
    kubectl apply -f flux-license-proxyserver.yaml
    ```

### Déployer sur Red Hat OpenShift (3 options)

1. **Option A (Chart standard avec surcharges OpenShift) :** installez le chart
   OCI avec `global.distro.openshift=true` et `global.distro.ubi=operator` :

    ```bash
    helm install kubedb oci://ghcr.io/appscode-charts/kubedb \
      --version v2026.11.15 \
      --namespace kubedb --create-namespace \
      --set-file global.license=/path/to/the/license.txt \
      --set global.distro.openshift=true \
      --set global.distro.ubi=operator \
      --set global.featureGates.MySQL=true \
      --set global.featureGates.MariaDB=true \
      --set global.featureGates.Elasticsearch=false \
      --set global.featureGates.Kafka=false \
      --set global.featureGates.MongoDB=false \
      --set global.featureGates.Postgres=false \
      --set global.featureGates.Redis=false \
      --wait --burst-limit=10000 --debug
    ```

    **NOTE :** Le chart détecte automatiquement l'API `project.openshift.io/v1`
    si `global.distro.openshift` reste à `false`.

2. **Option B (Chart certifié Red Hat) :** installez d'abord
   `kubedb-certified-crds`, puis `kubedb-certified` depuis le dépôt `appscode` :

    ```bash
    helm repo add appscode https://charts.appscode.com/stable/
    helm repo update

    helm upgrade -i kubedb-certified-crds appscode/kubedb-certified-crds \
      -n kubedb --create-namespace \
      --version=v2026.11.15

    helm upgrade -i kubedb-certified appscode/kubedb-certified \
      -n kubedb --create-namespace \
      --version=v2026.11.15 \
      --set-file global.license=/path/to/the/license.txt \
      --set global.featureGates.MySQL=true \
      --set global.featureGates.MariaDB=true \
      --set global.featureGates.Elasticsearch=false \
      --set global.featureGates.Kafka=false \
      --set global.featureGates.MongoDB=false \
      --set global.featureGates.Postgres=false \
      --set global.featureGates.Redis=false
    ```

    **ATTENTION :** Installez toujours `kubedb-certified-crds` avant
    `kubedb-certified`.
    Le chart `kubedb-certified` ne contient pas les CRD KubeDB.

3. **Option C (OperatorHub) :** installez le bundle certifié KubeDB dans la
   console OpenShift (**Operators -> OperatorHub -> KubeDB**).

4. Enregistrez la ressource `Kubedb` (`installer.kubedb.com/v1`) dans
   `kubedb.yaml` avec `license` ou `licenseSecretName` (clé `key.txt`) et
   appliquez-la avec `oc` :

    ```yaml
    apiVersion: installer.kubedb.com/v1
    kind: Kubedb
    metadata:
      name: kubedb
      namespace: kubedb
    spec:
      global:
        featureGates:
          Cassandra: false
          ClickHouse: false
          DB2: false
          DocumentDB: false
          Druid: false
          Elasticsearch: false
          HanaDB: false
          Hazelcast: false
          Ignite: false
          Kafka: false
          MariaDB: true
          Memcached: false
          Milvus: false
          MongoDB: false
          MSSQLServer: false
          MySQL: true
          Neo4j: false
          Oracle: false
          PerconaXtraDB: false
          PgBouncer: false
          Pgpool: false
          Postgres: false
          ProxySQL: false
          Qdrant: false
          RabbitMQ: false
          Redis: false
          Singlestore: false
          Solr: false
          Weaviate: false
          ZooKeeper: false
        imagePullSecrets: []
        insecureRegistries: []
        license: ""
        licenseSecretName: "kubedb-license"
        networkPolicy:
          enabled: false
        registry: ""
        registryFQDN: ""
    ```

    ```bash
    oc apply -f kubedb.yaml
    ```

## Vérification

1. Pour ArgoCD, vérifiez que les trois applications affichent `Synced` et
   `Healthy` :

    ```bash
    kubectl get applications -n argocd ace-user-roles license-proxyserver kubedb
    ```

2. Pour FluxCD, vérifiez le statut `READY=True` du `HelmRepository` et des
   `HelmRelease` :

    ```bash
    kubectl get helmrepository -n flux-system appscode-charts
    kubectl get helmrelease -A
    ```

3. Pour OpenShift OperatorHub, vérifiez la ressource `Kubedb` dans `kubedb` :

    ```bash
    oc get kubedb -n kubedb
    ```

4. Pour toutes les méthodes, vérifiez les pods opérateur et les CRD KubeDB :

    ```bash
    kubectl get pods --all-namespaces -l "app.kubernetes.io/instance=kubedb"
    kubectl get crd -l app.kubernetes.io/name=kubedb
    ```

## Retour arrière

1. Pour ArgoCD, supprimez les applications dans l'ordre inverse : `kubedb`,
   `license-proxyserver`, puis `ace-user-roles` :

    ```bash
    kubectl delete application -n argocd kubedb license-proxyserver ace-user-roles
    ```

2. Pour FluxCD, supprimez les `HelmRelease`, les Secrets de licence et le
   `HelmRepository` :

    ```bash
    kubectl delete helmrelease -n kubedb kubedb --ignore-not-found
    kubectl delete helmrelease -n kubeops license-proxyserver --ignore-not-found
    kubectl delete secret -n kubedb kubedb-license --ignore-not-found
    kubectl delete helmrepository -n flux-system appscode-charts --ignore-not-found
    ```

3. Pour OpenShift, exécutez la commande qui correspond à votre option
   d'installation :

    ```bash
    # Option A
    helm uninstall kubedb --namespace kubedb

    # Option B
    helm uninstall kubedb-certified --namespace kubedb
    helm uninstall kubedb-certified-crds --namespace kubedb

    # Option C
    oc delete -f kubedb.yaml
    ```

## Voir aussi

- [Installer KubeDB avec Helm 3 ou YAML](installer-operateur-kubedb-helm.md)
- [Gérer les déploiements MariaDB avec GitOps](deployer-avec-gitops.md)
- [Valeurs Helm et Feature Gates de l'opérateur](../../03-reference/configuration/valeurs-helm-et-feature-gates-operateur.md)
- [ADR-004 : Chart unifié et modèle de licence](../../04-explications/decisions-architecture/adr-004-chart-unifie-et-modele-licence-operateur.md)
