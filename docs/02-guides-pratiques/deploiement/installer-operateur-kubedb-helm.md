# Installer l'opérateur KubeDB (MySQL et MariaDB) avec Helm 3 ou YAML

Cette procédure installe l'opérateur KubeDB `v2026.11.15` avec Helm 3 ou des
manifestes YAML pour gérer MySQL et MariaDB.
Elle couvre aussi la licence, `license-proxyserver`, les sous-charts optionnels
et le plugin `kubectl dba`.

## Prérequis

- Disposez d'un cluster Kubernetes `>= 1.26.0` accessible avec `kubectl`.
- Installez Helm 3 sur votre poste d'administration.
- Disposez des droits `cluster-admin` pour installer les CRD et les webhooks.
- Obtenez une licence KubeDB gratuite ou un jeton `license-proxyserver`.
- Installez `krew` `>= v0.4.0` ou `curl` et `tar` pour le plugin `kubectl dba`.

## Consignes de sécurité

**ATTENTION :** Ne commitez jamais votre fichier `license.txt` ni votre jeton
`platform.token` dans un dépôt Git.
Une fuite expose vos droits de licence AppsCode.

**ATTENTION :** Limitez `global.insecureRegistries` aux seuls registres privés
dotés d'un certificat auto-signé.
L'ajout d'un domaine externe affaiblit la vérification TLS des images.

**ATTENTION :** N'installez pas `kubectl dba` depuis la branche `master` en
production avec `go get`.
La branche `master` contient des changements non documentés qui cassent les
commandes.

## Étapes

### Obtenir une licence KubeDB

1. Téléchargez une licence gratuite sur le portail [AppsCode License
   Server][appscode-license].

2. Pour automatiser la licence en CI/CD, déployez le service
   [offline-license-server][offline-license].

3. Pour une licence Entreprise ou une extension d'essai, écrivez à
   `sales@appscode.com`.

### Restreindre les moteurs à MySQL et MariaDB

1. Enregistrez `values-mysql-mariadb.yaml` pour activer uniquement `MySQL` et
   `MariaDB` et désactiver les cinq autres moteurs par défaut :

    ```yaml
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

    **NOTE :** Par défaut, le chart `kubedb` active sept moteurs :
    `Elasticsearch`, `Kafka`, `MariaDB`, `MongoDB`, `MySQL`, `Postgres` et
    `Redis`.

2. Pour activer des sous-charts optionnels dès l'installation, ajoutez les
   blocs requis dans `values-mysql-mariadb.yaml` :

    ```yaml
    kubedb-schema-manager:
      enabled: true
    kubedb-courier:
      enabled: true
    supervisor:
      enabled: true
    kubedb-metrics:
      enabled: true
    ```

    **NOTE :** Activez `kubedb-schema-manager` pour `MySQLDatabase` et
    `kubedb-courier` pour les branches et migrations.
    Activez `supervisor` pour les recommandations et `kubedb-metrics` pour les
    métriques avancées.

### Installer l'opérateur avec Helm 3 et un fichier de licence

1. Installez le chart OCI `oci://ghcr.io/appscode-charts/kubedb` version
   `v2026.11.15` dans l'espace de noms `kubedb` :

    ```bash
    helm install kubedb oci://ghcr.io/appscode-charts/kubedb \
      --version v2026.11.15 \
      --namespace kubedb --create-namespace \
      --set-file global.license=/path/to/the/license.txt \
      --values values-mysql-mariadb.yaml \
      --wait --burst-limit=10000 --debug
    ```

2. Si vous préférez passer les `featureGates` en ligne de commande, exécutez :

    ```bash
    helm upgrade -i kubedb oci://ghcr.io/appscode-charts/kubedb \
      --version v2026.11.15 \
      --namespace kubedb --create-namespace \
      --set-file global.license=/path/to/the/license.txt \
      --set global.featureGates.MySQL=true \
      --set global.featureGates.MariaDB=true \
      --set global.featureGates.Elasticsearch=false \
      --set global.featureGates.Kafka=false \
      --set global.featureGates.MongoDB=false \
      --set global.featureGates.Postgres=false \
      --set global.featureGates.Redis=false \
      --wait --burst-limit=10000 --debug
    ```

3. Si vos registres privés utilisent des certificats auto-signés, déclarez les
   domaines avec `global.insecureRegistries` :

    ```bash
    helm install kubedb oci://ghcr.io/appscode-charts/kubedb \
      --version v2026.11.15 \
      --namespace kubedb --create-namespace \
      --set global.insecureRegistries[0]=hub.example.com \
      --set global.insecureRegistries[1]=hub2.example.com \
      --set-file global.license=/path/to/the/license.txt \
      --values values-mysql-mariadb.yaml \
      --wait --burst-limit=10000 --debug
    ```

### Installer avec license-proxyserver (alternative)

1. Générez un jeton en ligne sur la plateforme AppsCode pour
   `license-proxyserver`.

2. Installez `license-proxyserver` `v2026.2.16` dans l'espace de noms `kubeops`
   avec votre jeton :

    ```bash
    helm install license-proxyserver oci://ghcr.io/appscode-charts/license-proxyserver \
      --version v2026.2.16 \
      --namespace kubeops --create-namespace \
      --set platform.baseURL=https://appscode.com \
      --set platform.token=<your-token> \
      --wait --burst-limit=10000 --debug
    ```

3. Installez KubeDB sans l'option `--set-file global.license` :

    ```bash
    helm install kubedb oci://ghcr.io/appscode-charts/kubedb \
      --version v2026.11.15 \
      --namespace kubedb --create-namespace \
      --values values-mysql-mariadb.yaml \
      --wait --burst-limit=10000 --debug
    ```

    **NOTE :** `license-proxyserver` distribue les jetons de licence à KubeDB
    et aux autres opérateurs AppsCode du cluster.

### Installer avec des manifestes YAML bruts

1. Si vous n'utilisez pas le moteur d'installation Helm, générez les manifestes
   avec `--set global.skipCleaner=true` et appliquez-les avec `kubectl` :

    ```bash
    helm template kubedb oci://ghcr.io/appscode-charts/kubedb \
      --version v2026.11.15 \
      --namespace kubedb --create-namespace \
      --set-file global.license=/path/to/the/license.txt \
      --values values-mysql-mariadb.yaml \
      --set global.skipCleaner=true | kubectl apply -f -
    ```

2. Si vos registres privés utilisent des certificats auto-signés, ajoutez
   `global.insecureRegistries` à `helm template` :

    ```bash
    helm template kubedb oci://ghcr.io/appscode-charts/kubedb \
      --version v2026.11.15 \
      --namespace kubedb --create-namespace \
      --set-file global.license=/path/to/the/license.txt \
      --values values-mysql-mariadb.yaml \
      --set global.insecureRegistries[0]=hub.example.com \
      --set global.insecureRegistries[1]=hub2.example.com \
      --set global.skipCleaner=true | kubectl apply -f -
    ```

### Installer le plugin kubectl dba (v0.69.0)

1. Avec Krew, mettez à jour `krew` vers `v0.4.0` ou supérieur et vérifiez la
   version :

    ```bash
    kubectl krew upgrade
    kubectl krew version
    ```

2. Ajoutez l'index Krew `appscode`, mettez-le à jour et installez
   `appscode/dba` :

    ```bash
    kubectl krew index add appscode https://github.com/appscode/krew-index.git
    kubectl krew index list
    kubectl krew update
    kubectl krew install appscode/dba
    ```

3. Si le plugin est déjà présent, mettez-le à niveau avec
   `kubectl krew upgrade`.

4. Sans Krew, téléchargez le binaire `v0.69.0` adapté à votre système dans
   `/usr/local/bin/kubectl-dba` :

    ```bash
    # Linux amd64
    curl -o kubectl-dba.tar.gz -fsSL \
      https://github.com/kubedb/cli/releases/download/v0.69.0/kubectl-dba-linux-amd64.tar.gz \
      && tar zxvf kubectl-dba.tar.gz \
      && chmod +x kubectl-dba-linux-amd64 \
      && sudo mv kubectl-dba-linux-amd64 /usr/local/bin/kubectl-dba \
      && rm kubectl-dba.tar.gz LICENSE.md

    # macOS amd64
    curl -o kubectl-dba.tar.gz -fsSL \
      https://github.com/kubedb/cli/releases/download/v0.69.0/kubectl-dba-darwin-amd64.tar.gz \
      && tar zxvf kubectl-dba.tar.gz \
      && chmod +x kubectl-dba-darwin-amd64 \
      && sudo mv kubectl-dba-darwin-amd64 /usr/local/bin/kubectl-dba \
      && rm kubectl-dba.tar.gz LICENSE.md
    ```

## Vérification

1. Vérifiez que tous les pods opérateur KubeDB affichent `1/1 Running` :

    ```bash
    kubectl get pods --all-namespaces -l "app.kubernetes.io/instance=kubedb"
    ```

    Sortie attendue :

    ```text
    NAME                                            READY   STATUS    RESTARTS   AGE
    kubedb-kubedb-autoscaler-b5dd47dc5-bxnrq        1/1     Running   0          48s
    kubedb-kubedb-ops-manager-6f766b86c6-h9m66      1/1     Running   0          48s
    kubedb-kubedb-provisioner-6fd44d5784-d8v9c      1/1     Running   0          48s
    kubedb-kubedb-webhook-server-6cf469bdf4-72wvz   1/1     Running   0          48s
    ```

2. Vérifiez que l'opérateur a enregistré les CRD KubeDB :

    ```bash
    kubectl get crd -l app.kubernetes.io/name=kubedb
    ```

3. Vérifiez que les catalogues `MySQLVersion` et `MariaDBVersion` sont peuplés :

    ```bash
    kubectl get mysqlversions,mariadbversions
    ```

4. Vérifiez que le plugin `kubectl dba` répond en version `v0.69.0` :

    ```bash
    kubectl dba version
    ```

## Retour arrière

1. Si l'installation utilise Helm 3, désinstallez la release `kubedb` :

    ```bash
    helm uninstall kubedb --namespace kubedb
    ```

2. Si l'installation utilise des manifestes YAML, supprimez les ressources
   générées avec `helm template` :

    ```bash
    helm template kubedb oci://ghcr.io/appscode-charts/kubedb \
      --version v2026.11.15 \
      --namespace kubedb \
      --set-file global.license=/path/to/the/license.txt \
      --values values-mysql-mariadb.yaml \
      --set global.skipCleaner=true | kubectl delete -f -
    ```

3. Si vous avez installé `license-proxyserver`, désinstallez la release dans
   `kubeops` :

    ```bash
    helm uninstall license-proxyserver --namespace kubeops
    ```

4. Pour retirer le plugin CLI, exécutez `kubectl krew uninstall dba` ou
   supprimez `/usr/local/bin/kubectl-dba`.

## Voir aussi

- [Installation déconnectée](installer-operateur-kubedb-air-gapped.md)
- [Déployer KubeDB avec ArgoCD, FluxCD ou OpenShift](installer-operateur-kubedb-gitops-openshift.md)
- [Mettre à jour KubeDB et renouveler la licence](../exploitation/mettre-a-jour-et-renouveler-licence-operateur.md)
- [Valeurs Helm et Feature Gates de l'opérateur](../../03-reference/configuration/valeurs-helm-et-feature-gates-operateur.md)
- [ADR-004 : Chart unifié et modèle de licence](../../04-explications/decisions-architecture/adr-004-chart-unifie-et-modele-licence-operateur.md)

[appscode-license]: https://appscode.com/issue-license?p=kubedb
[offline-license]: https://github.com/appscode/offline-license-server#offline-license-server
