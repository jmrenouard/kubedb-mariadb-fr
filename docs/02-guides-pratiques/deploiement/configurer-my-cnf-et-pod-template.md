# Configurer un fichier my.cnf et un PodTemplate personnalisés

Cette procédure déploie MariaDB `12.3.2` avec un fichier de configuration
personnalisé `.cnf` dans un Secret et des options `spec.podTemplate`.

## Prérequis

- Disposez d'un cluster Kubernetes accessible avec `kubectl`.
- Installez l'opérateur KubeDB `v2026.11.15` dans le cluster.
- Vérifiez la disponibilité de la `StorageClass` nommée `standard`.
- Vérifiez la présence de la version `12.3.2` dans `MariaDBVersion`.

## Consignes de sécurité

**ATTENTION :** Validez la syntaxe de chaque directive `[mysqld]` avant de créer
le Secret.
Une directive invalide bloque le démarrage du pod MariaDB.

**ATTENTION :** N'ajoutez aucun mot de passe en clair dans
`spec.podTemplate.spec.containers[].env`.
Utilisez un Secret Kubernetes pour protéger les identifiants.

## Étapes

### Préparer l'espace de noms

1. Créez l'espace de noms `demo` :

    ```bash
    kubectl create ns demo
    kubectl get ns demo
    ```

### Déployer MariaDB avec un fichier my.cnf personnalisé

1. Créez le fichier local `md-config.cnf` avec `max_connections` et
   `read_buffer_size` :

    ```bash
    cat <<EOF > md-config.cnf
    [mysqld]
    max_connections = 200
    read_buffer_size = 1048576
    EOF
    ```

2. Créez le Secret Kubernetes `md-configuration` depuis ce fichier :

    ```bash
    kubectl create secret generic -n demo md-configuration \
      --from-file=./md-config.cnf
    ```

3. Vérifiez le contenu du Secret `md-configuration` :

    ```bash
    kubectl get secret -n demo md-configuration -o yaml
    ```

4. Enregistrez `md-custom.yaml` avec `spec.configuration.secretName` :

    ```yaml
    apiVersion: kubedb.com/v1
    kind: MariaDB
    metadata:
      name: sample-mariadb
      namespace: demo
    spec:
      version: "12.3.2"
      configuration:
        secretName: md-configuration
      storageType: Durable
      storage:
        storageClassName: "standard"
        accessModes:
          - ReadWriteOnce
        resources:
          requests:
            storage: 1Gi
      deletionPolicy: WipeOut
    ```

5. Appliquez le manifeste `md-custom.yaml` :

    ```bash
    kubectl apply -f md-custom.yaml
    ```

**NOTE :** L'opérateur KubeDB lit le Secret `md-configuration` et applique les
directives dans `/etc/mysql/conf.d` sans monter de volume.

### Déployer MariaDB avec un PodTemplate personnalisé

1. Si `sample-mariadb` existe déjà dans `demo`, supprimez-le avant ce test.

2. Enregistrez `md-misc-config.yaml` avec `env`, `args` et `resources` dans
   `spec.podTemplate` :

    ```yaml
    apiVersion: kubedb.com/v1
    kind: MariaDB
    metadata:
      name: sample-mariadb
      namespace: demo
    spec:
      version: "12.3.2"
      storageType: Durable
      storage:
        storageClassName: "standard"
        accessModes:
          - ReadWriteOnce
        resources:
          requests:
            storage: 1Gi
      podTemplate:
        spec:
          containers:
            - name: mariadb
              env:
                - name: MYSQL_DATABASE
                  value: mdDB
              args:
                - --character-set-server=utf8mb4
              resources:
                requests:
                  memory: "1Gi"
                  cpu: "250m"
      deletionPolicy: WipeOut
    ```

3. Appliquez le manifeste `md-misc-config.yaml` :

    ```bash
    kubectl create -f md-misc-config.yaml
    ```

**NOTE :** `spec.podTemplate` accepte aussi `annotations`, `initContainers`,
`imagePullSecrets`, `nodeSelector`, `schedulerName`, `tolerations`,
`priorityClassName`, `priority` et `securityContext`.

## Vérification

### Vérifier l'état du pod et les journaux

1. Vérifiez que la ressource `MariaDB` atteint `Ready` et que le pod tourne :

    ```bash
    kubectl get mariadb,pod -n demo
    ```

2. Examinez les journaux jusqu'à la ligne `mysqld: ready for connections.` :

    ```bash
    kubectl logs -f -n demo sample-mariadb-0
    ```

### Vérifier les variables my.cnf appliquées

1. Ouvrez une session MariaDB sur `sample-mariadb-0` :

    ```bash
    kubectl exec -it -n demo sample-mariadb-0 -- bash
    mariadb -u${MYSQL_ROOT_USERNAME} -p${MYSQL_ROOT_PASSWORD}
    ```

2. Exécutez les requêtes de vérification des directives personnalisées :

    ```sql
    SHOW VARIABLES LIKE 'max_connections';
    SHOW VARIABLES LIKE 'read_buffer_size';
    ```

3. Confirmez `max_connections = 200` et `read_buffer_size = 1048576`.

### Vérifier les paramètres PodTemplate appliqués

1. Dans la session MariaDB du pod configuré avec `md-misc-config.yaml`, listez
   les bases et les jeux de caractères :

    ```sql
    SHOW DATABASES;
    SHOW VARIABLES LIKE 'char%';
    ```

2. Confirmez la présence de la base `mdDB` et `character_set_server = utf8mb4`.

## Retour arrière

1. Supprimez la ressource `MariaDB` dans `demo` :

    ```bash
    kubectl delete mariadb -n demo sample-mariadb
    ```

2. Supprimez le Secret `md-configuration` et l'espace de noms `demo` :

    ```bash
    kubectl delete secret -n demo md-configuration --ignore-not-found
    kubectl delete ns demo
    ```

3. Pour modifier les paramètres sur une base active sans suppression, utilisez
   un `MariaDBOpsRequest` de type `Reconfigure`.

## Sections associées

- [Spécification MariaDB et AppBinding](../../03-reference/configuration/specification-mariadb-et-appbinding.md)
- [Cycle de vie MariaDB dans KubeDB](../../04-explications/vue-architecture/cycle-de-vie-kubedb-mariadb.md)
- [Reconfigurer les paramètres MariaDB](../exploitation/reconfigurer-parametres-mariadb.md)
