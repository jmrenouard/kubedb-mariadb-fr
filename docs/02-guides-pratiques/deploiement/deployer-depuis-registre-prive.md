# Déployer MariaDB depuis un registre de conteneurs privé

Cette procédure déploie MariaDB `12.3.2` à partir d'images miroir stockées dans
un registre de conteneurs privé avec un Secret `docker-registry`.

## Prérequis

- Disposez d'un cluster Kubernetes accessible avec `kubectl`.
- Disposez d'un registre privé avec des identifiants de lecture et d'écriture.
- Installez `docker` ou un outil équivalent pour copier les images vers le
  registre privé.
- Vérifiez la disponibilité de la `StorageClass` nommée `standard`.

## Consignes de sécurité

**ATTENTION :** Limitez les droits du compte `DOCKER_USER` dans le Secret
`myregistrykey` au seul accès en lecture (`pull`).
Un compte doté de droits d'écriture expose les images du registre.

**ATTENTION :** Ne publiez jamais `DOCKER_PASSWORD` dans un dépôt Git ni dans
un journal de console.

## Étapes

### Identifier et copier les images MariaDB requises

1. Listez les images des ressources `MariaDBVersion` non dépréciées :

    ```bash
    kubectl get mariadbversions -n kube-system \
      -o=custom-columns=NAME:.metadata.name,VERSION:.spec.version,DB_IMAGE:.spec.db.image,EXPORTER_IMAGE:.spec.exporter.image,INITCONTAINER_IMAGE:.spec.initContainer.image,DEPRECATED:.spec.deprecated
    ```

2. Copiez vers votre registre privé les images `kubedb/operator`,
   `kubedb/mariadb`, `kubedb/mysqld-exporter`, `mariadb-coordinator` et
   `busybox`.

3. Pour la version `12.3.2`, vérifiez que l'image source
   `ghcr.io/appscode-images/mariadb:12.3.2-noble` est présente dans votre
   registre privé.

### Mettre à jour le catalogue MariaDBVersion

1. Enregistrez la ressource `MariaDBVersion` dans `mariadb-version-12.3.2.yaml`.
   Remplacez `PRIVATE_REGISTRY` par l'adresse de votre registre :

    ```yaml
    apiVersion: catalog.kubedb.com/v1alpha1
    kind: MariaDBVersion
    metadata:
      name: 12.3.2
    spec:
      coordinator:
        image: PRIVATE_REGISTRY/mariadb-coordinator:v0.40.0
      db:
        image: PRIVATE_REGISTRY/mariadb:12.3.2
      exporter:
        image: PRIVATE_REGISTRY/mysqld-exporter:v0.11.0
      initContainer:
        image: PRIVATE_REGISTRY/busybox
      maxscale:
        image: mariadb/maxscale:24.02.4
        securityContext:
          runAsUser: 995
      podSecurityPolicies:
        databasePolicyName: maria-db
      version: 12.3.2
    ```

2. Appliquez le catalogue personnalisé dans le cluster :

    ```bash
    kubectl apply -f mariadb-version-12.3.2.yaml
    ```

### Créer l'espace de noms et le Secret ImagePullSecret

1. Créez l'espace de noms isolé `demo` :

    ```bash
    kubectl create ns demo
    ```

2. Créez le Secret `myregistrykey` de type `docker-registry` dans `demo` :

    ```bash
    kubectl create secret docker-registry -n demo myregistrykey \
      --docker-server=DOCKER_REGISTRY_SERVER \
      --docker-username=DOCKER_USER \
      --docker-email=DOCKER_EMAIL \
      --docker-password=DOCKER_PASSWORD
    ```

3. Lors de l'installation de l'opérateur KubeDB, passez les drapeaux
   `--docker-registry` et `--image-pull-secret` avec vos valeurs privées.

### Déployer MariaDB avec imagePullSecrets

1. Enregistrez le manifeste suivant dans `md-pvt-reg.yaml` :

    ```yaml
    apiVersion: kubedb.com/v1
    kind: MariaDB
    metadata:
      name: md-pvt-reg
      namespace: demo
    spec:
      version: "12.3.2"
      storage:
        storageClassName: "standard"
        accessModes:
          - ReadWriteOnce
        resources:
          requests:
            storage: 1Gi
      podTemplate:
        spec:
          imagePullSecrets:
            - name: myregistrykey
      deletionPolicy: WipeOut
    ```

2. Appliquez le manifeste dans l'espace de noms `demo` :

    ```bash
    kubectl apply -f md-pvt-reg.yaml
    ```

## Vérification

1. Vérifiez que le pod `md-pvt-reg-0` atteint l'état `1/1 Running` :

    ```bash
    kubectl get pods -n demo
    ```

2. Vérifiez que les images viennent bien de votre registre privé :

    ```bash
    kubectl describe pod -n demo md-pvt-reg-0
    ```

3. Confirmez l'absence d'erreur `ImagePullBackOff` ou `ErrImagePull` dans la
   section `Events`.

## Retour arrière

1. Supprimez la ressource `MariaDB` `md-pvt-reg` :

    ```bash
    kubectl delete mariadb -n demo md-pvt-reg
    ```

2. Supprimez le Secret `myregistrykey` et l'espace de noms `demo` :

    ```bash
    kubectl delete secret -n demo myregistrykey --ignore-not-found
    kubectl delete ns demo
    ```

3. Si besoin, restaurez la ressource `MariaDBVersion` `12.3.2` par défaut du
   catalogue KubeDB.

## Sections associées

- [Catalogue des CRD et versions MariaDB](../../03-reference/architecture-specs/matrice-crd-et-catalogue-versions.md)
- [Cycle de vie MariaDB dans KubeDB](../../04-explications/vue-architecture/cycle-de-vie-kubedb-mariadb.md)
