# Gérer les déploiements MariaDB avec GitOps

Cette procédure gère un cluster MariaDB et ses opérations Day-2 avec KubeDB
GitOps et ArgoCD.

## Prérequis

- Disposez d'un cluster Kubernetes accessible avec `kubectl`.
- Installez l'opérateur KubeDB `v2026.11.15` avec le drapeau
  `--set kubedb-crd-manager.installGitOpsCRDs=true`.
- Installez ArgoCD dans le cluster et `argocd` CLI sur votre poste.
- Disposez d'un dépôt Git configuré avec un dossier `kubedb/`.
- Installez `cert-manager` pour l'étape TLS et Prometheus pour l'étape de
  surveillance.

## Consignes de sécurité

**ATTENTION :** Ne stockez aucun secret en clair dans un dépôt Git public.
Chiffrez les manifests de Secret ou utilisez un gestionnaire de secrets externe
en production.

**ATTENTION :** N'activez pas `deletionPolicy: WipeOut` sur un cluster GitOps
de production.
Une suppression du manifeste dans Git efface alors toutes les données.

## Étapes

### Préparer les espaces de noms et l'application ArgoCD

1. Créez les espaces de noms `monitoring` et `demo` :

    ```bash
    kubectl create ns monitoring
    kubectl create ns demo
    ```

2. Créez l'application ArgoCD selon le type de dépôt Git.

    Pour un dépôt public :

    ```bash
    argocd app create kubedb --repo <repo-url> --path kubedb \
      --dest-server https://kubernetes.default.svc --dest-namespace demo
    ```

    Pour un dépôt privé en HTTPS :

    ```bash
    argocd app create kubedb --repo <repo-url> --path kubedb \
      --dest-server https://kubernetes.default.svc --dest-namespace demo \
      --username <username> --password <github-token>
    ```

    Pour un dépôt privé en SSH :

    ```bash
    argocd repo add <ssh-repo-url> \
      --ssh-private-key-path <path-to-private-key>
    argocd app create <application-name> \
      --repo <repository-url> \
      --path <repository-path> \
      --dest-server <kubernetes-api-server> \
      --dest-namespace <target-namespace>
    ```

### Déployer la ressource MariaDB GitOps initiale

1. Créez le fichier `kubedb/MariaDB.yaml` dans votre dépôt Git :

    ```yaml
    apiVersion: gitops.kubedb.com/v1alpha1
    kind: MariaDB
    metadata:
      name: mariadb-gitops
      namespace: demo
    spec:
      version: "11.8.5"
      replicas: 3
      storageType: Durable
      deletionPolicy: WipeOut
      storage:
        storageClassName: longhorn
        accessModes:
          - ReadWriteOnce
        resources:
          requests:
            storage: 1Gi
    ```

2. Validez et poussez `kubedb/MariaDB.yaml` dans Git pour synchroniser ArgoCD.

3. Vérifiez que l'opérateur GitOps crée la ressource `mariadb.kubedb.com` :

    ```bash
    kubectl get mariadb.gitops.kubedb.com,mariadb.kubedb.com -n demo
    kubectl get petset,pod,secret,service,appbinding -n demo \
      -l 'app.kubernetes.io/instance=mariadb-gitops'
    ```

### Appliquer les mises à jour Day-2 par Git

1. Pour ajuster CPU et mémoire (`VerticalScaling`), ajoutez `podTemplate` dans
   `kubedb/MariaDB.yaml`, validez et poussez :

    ```yaml
      podTemplate:
        spec:
          containers:
            - name: mariadb
              resources:
                requests:
                  memory: "1.2Gi"
                  cpu: "0.6"
                limits:
                  memory: "1.2Gi"
                  cpu: "0.6"
    ```

2. Pour ajuster les réplicas (`HorizontalScaling`), modifiez `spec.replicas` de
   `3` à `5` dans `kubedb/MariaDB.yaml`, validez et poussez.

3. Pour étendre le stockage (`VolumeExpansion`), modifiez
   `spec.storage.resources.requests.storage` à `2Gi`, validez et poussez.

4. Pour reconfigurer MariaDB (`Reconfigure`), créez
   `kubedb/md-configuration.yaml` et ajoutez `spec.configuration.secretName:
   md-configuration` :

    ```yaml
    apiVersion: v1
    kind: Secret
    metadata:
      name: md-configuration
      namespace: demo
    type: Opaque
    stringData:
      user.cnf: |
        [mysqld]
        max_connections = 200
        read_buffer_size = 1048576
    ```

5. Pour renouveler les identifiants (`RotateAuth`), créez `kubedb/md-auth.yaml`
   et ajoutez `spec.authSecret` (`kind: Secret`, `name: mdauth`) :

    ```yaml
    apiVersion: v1
    kind: Secret
    metadata:
      name: mdauth
      namespace: demo
    type: kubernetes.io/basic-auth
    stringData:
      username: root
      password: md-secret
    ```

6. Pour activer TLS (`ReconfigureTLS`), créez le certificat CA, le Secret
   `md-ca` et `kubedb/md-issuer.yaml`, puis ajoutez `requireSSL: true` et `tls`
   dans `kubedb/MariaDB.yaml` :

    ```bash
    openssl req -x509 -nodes -days 365 -newkey rsa:2048 \
      -keyout ./ca.key -out ./ca.crt -subj "/CN=mariadb/O=kubedb"
    kubectl create secret tls md-ca --cert=ca.crt --key=ca.key -n demo
    ```

    ```yaml
    apiVersion: cert-manager.io/v1
    kind: Issuer
    metadata:
      name: md-issuer
      namespace: demo
    spec:
      ca:
        secretName: md-ca
    ```

    ```yaml
      requireSSL: true
      tls:
        issuerRef:
          apiGroup: cert-manager.io
          kind: Issuer
          name: md-issuer
        certificates:
          - alias: server
            subject:
              organizations:
                - kubedb:server
            dnsNames:
              - localhost
            ipAddresses:
              - "127.0.0.1"
    ```

7. Pour mettre à jour vers `12.3.2` (`UpdateVersion`), changez `spec.version` à
   `"12.3.2"` dans `kubedb/MariaDB.yaml`, validez et poussez.

8. Pour activer Prometheus (`Restart`), ajoutez `spec.monitor` dans
   `kubedb/MariaDB.yaml`, validez et poussez :

    ```yaml
      monitor:
        agent: prometheus.io/operator
        prometheus:
          serviceMonitor:
            labels:
              release: prometheus
            interval: 10s
    ```

**NOTE :** Chaque changement poussé dans Git crée automatiquement un
`MariaDBOpsRequest` correspondant dans l'espace de noms `demo`.

## Vérification

1. Vérifiez que `mariadb-gitops` affiche `12.3.2` et `Ready`, et que tous les
   `MariaDBOpsRequest` affichent `Successful` :

    ```bash
    kubectl get md,mariadbopsrequest -n demo
    ```

2. Vérifiez les ressources du conteneur, le nombre de pods et la taille des
   PVC :

    ```bash
    kubectl get pod -n demo mariadb-gitops-0 -o json | \
      jq '.spec.containers[0].resources'
    kubectl get pod,pvc -n demo -l 'app.kubernetes.io/instance=mariadb-gitops'
    ```

3. Vérifiez l'image `12.3.2` déployée sur le `PetSet` et les pods :

    ```bash
    kubectl get mariadb -n demo mariadb-gitops -o=jsonpath='{.spec.version}{"\n"}'
    kubectl get petset -n demo mariadb-gitops \
      -o=jsonpath='{.spec.template.spec.containers[0].image}{"\n"}'
    kubectl get pod -n demo mariadb-gitops-0 \
      -o=jsonpath='{.spec.containers[0].image}{"\n"}'
    ```

4. Confirmez que l'image correspond à
   `ghcr.io/appscode-images/mariadb:12.3.2-noble` et que Prometheus collecte la
   cible.

## Retour arrière

1. Si un changement GitOps échoue, annulez le commit dans Git avec `git revert`
   et poussez sur le dépôt suivi par ArgoCD.

2. Vérifiez qu'ArgoCD resynchronise l'état précédent et qu'aucun
   `MariaDBOpsRequest` ne reste en échec :

    ```bash
    kubectl get mariadbopsrequest -n demo
    ```

3. Pour nettoyer l'environnement de test, supprimez l'application ArgoCD et les
   espaces de noms `demo` et `monitoring`.

## Sections associées

- [Spécification MariaDB et AppBinding](../../03-reference/configuration/specification-mariadb-et-appbinding.md)
- [Autoscaling, recommandations, GitOps et migration](../../04-explications/analyses-internes/boucles-autoscaling-gitops-migration.md)
