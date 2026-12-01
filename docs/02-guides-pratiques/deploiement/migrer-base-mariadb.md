# Migrer une base MariaDB avec MariaDBMigration

Cette procédure migre une base MariaDB externe (auto-hébergée, AWS RDS ou Azure)
vers MariaDB géré par KubeDB avec `MariaDBMigration`.

## Prérequis

- Disposez d'un cluster Kubernetes accessible avec `kubectl`.
- Installez KubeDB `v2026.11.15` avec l'opérateur `kubedb-courier` activé.
- Vérifiez la connectivité réseau entre le cluster Kubernetes et la base
  source.
- Activez la journalisation binaire sur la source avec `binlog_format=ROW` et
  `binlog_row_image=FULL`.
- Prévoyez un stockage suffisant sur le cluster cible selon la taille de la
  source.

## Consignes de sécurité

**ATTENTION :** Arrêtez toutes les écritures sur la base source avant la
bascule finale.
Des écritures tardives sur la source après le retrait de `MariaDBMigration`
causent une perte de données.

**ATTENTION :** Attribuez uniquement les privilèges minimaux à l'utilisateur
`migrator` sur la source.
N'utilisez pas le compte administrateur principal pour le flux CDC.

## Étapes

### Préparer la base source et l'utilisateur de migration

1. Créez l'espace de noms `demo` dans le cluster Kubernetes :

    ```bash
    kubectl create ns demo
    ```

2. Sur une source auto-hébergée, ajoutez ces directives dans `my.cnf` et
   redémarrez MariaDB :

    ```ini
    [mysqld]
    log_bin          = mysql-bin
    binlog_format    = ROW
    binlog_row_image = FULL
    ```

    **NOTE :** Sur AWS RDS, activez les sauvegardes automatiques et configurez
    un Parameter Group.
    Sur Azure, activez les sauvegardes et réglez les paramètres serveur.

3. Connectez-vous à la source et vérifiez les variables binlog :

    ```bash
    mysql -h <rds-endpoint>.rds.amazonaws.com -u admin -p
    ```

    ```sql
    SHOW VARIABLES LIKE 'log_bin';
    SHOW VARIABLES LIKE 'binlog_format';
    SHOW VARIABLES LIKE 'binlog_row_image';
    ```

4. Créez l'utilisateur `migrator` avec les privilèges CDC et d'instantané :

    ```sql
    CREATE USER 'migrator'@'%' IDENTIFIED BY '<password>';

    -- Privileges for CDC binlog streaming
    GRANT REPLICATION SLAVE, REPLICATION CLIENT ON *.* TO 'migrator'@'%';

    -- Privileges for schema dump and initial snapshot
    GRANT SELECT, SHOW DATABASES, SHOW VIEW, TRIGGER, EVENT, LOCK TABLES, PROCESS
      ON *.* TO 'migrator'@'%';

    FLUSH PRIVILEGES;
    SHOW GRANTS FOR 'migrator'@'%';
    ```

5. Pour un test isolé, créez la base `shop` et la table `orders` sur la
   source :

    ```sql
    CREATE DATABASE shop;
    USE shop;

    CREATE TABLE orders (
      id            INT AUTO_INCREMENT PRIMARY KEY,
      customer_name VARCHAR(100) NOT NULL,
      product       VARCHAR(100) NOT NULL,
      quantity      INT          NOT NULL DEFAULT 1,
      status        VARCHAR(20)  NOT NULL DEFAULT 'pending',
      created_at    TIMESTAMP    NOT NULL DEFAULT CURRENT_TIMESTAMP
    );

    INSERT INTO orders (customer_name, product, quantity, status) VALUES
      ('Alice', 'Laptop',     1, 'shipped'),
      ('Bob',   'Headphones', 2, 'pending'),
      ('Carol', 'Keyboard',   3, 'delivered');
    ```

### Configurer le Secret et l'AppBinding source

1. Créez le Secret `source-mariadb-auth` dans l'espace de noms `demo` :

    ```bash
    kubectl create secret generic source-mariadb-auth -n demo \
      --type=kubernetes.io/basic-auth \
      --from-literal=username=migrator \
      --from-literal=password=<password>
    ```

2. Si la source active TLS, créez le Secret `ca-secret` :

    ```bash
    kubectl create secret generic ca-secret \
      --from-file=ca.crt=$CERT_PATH/ca.crt \
      --namespace=demo
    ```

    **NOTE :** Pour mTLS, ajoutez `--from-file=tls.crt=$CERT_PATH/tls.crt` et
    `--from-file=tls.key=$CERT_PATH/tls.key` au Secret `ca-secret`.

3. Enregistrez et appliquez l'`AppBinding` `source-mariadb.yaml` :

    ```yaml
    apiVersion: appcatalog.appscode.com/v1alpha1
    kind: AppBinding
    metadata:
      name: source-mariadb
      namespace: demo
    spec:
      type: mariadb
      version: "10.5.23"
      clientConfig:
        url: "mariadb://<rds-endpoint>.rds.amazonaws.com:3306"
      secret:
        name: source-mariadb-auth
      # Omit tlsSecret if TLS is disabled on the source
      tlsSecret:
        name: ca-secret
    ```

    ```bash
    kubectl apply -f source-mariadb.yaml
    ```

### Déployer la base cible KubeDB

1. Enregistrez et appliquez `target-mariadb.yaml` avec une taille adaptée à la
   source :

    ```yaml
    apiVersion: kubedb.com/v1
    kind: MariaDB
    metadata:
      name: target-mariadb
      namespace: demo
    spec:
      version: "10.5.23"
      storageType: Durable
      storage:
        storageClassName: "local-path"
        accessModes:
          - ReadWriteOnce
        resources:
          requests:
            storage: 20Gi
      deletionPolicy: WipeOut
    ```

    ```bash
    kubectl create -f target-mariadb.yaml
    ```

    **NOTE :** KubeDB crée automatiquement l'`AppBinding` `target-mariadb`.
    Adaptez `spec.version` à votre source ou utilisez `"12.3.2"` pour MariaDB
    12.3.2.

2. Attendez que `target-mariadb` atteigne la phase `Ready`.

### Lancer la ressource MariaDBMigration

1. Enregistrez et appliquez `mariadb-migrate.yaml` :

    ```yaml
    apiVersion: courier.kubedb.com/v1alpha1
    kind: MariaDBMigration
    metadata:
      name: mariadb-migrate
      namespace: demo
    spec:
      source:
        connectionInfo:
          appBinding:
            name: source-mariadb
            namespace: demo
          dbName: "mysql"
          maxConnections: 100
        schema:
          enabled: true
          database:
            - shop
          excludeDatabase: []
        snapshot:
          enabled: true
          pipeline:
            workers: 3
            sinkers: 4
            buffer: 12
            write_batch_size: 200
            read_batch_size: 1000
        streaming:
          enabled: true
      target:
        connectionInfo:
          appBinding:
            name: target-mariadb
            namespace: demo
          dbName: "mysql"
          maxConnections: 100
    ```

    ```bash
    kubectl apply -f mariadb-migrate.yaml
    ```

### Basculer le trafic applicatif

1. Surveillez l'avancement jusqu'à `STAGE: Streaming`, `LAG: 0B` et `PROGRESS:
   100%` :

    ```bash
    watch kubectl get mariadbmigrations -n demo
    ```

2. Arrêtez toutes les écritures applicatives sur la base source.

3. Attendez que `LAG` reste exactement à `0B`.

4. Supprimez la ressource `MariaDBMigration` pour clore le flux CDC :

    ```bash
    kubectl delete mariadbmigrations -n demo mariadb-migrate
    ```

5. Mettez à jour la chaîne de connexion applicative vers `target-mariadb`.

## Vérification

1. Une fois le stade `Streaming` atteint, vérifiez l'instantané initial sur la
   cible :

    ```bash
    kubectl exec -it -n demo target-mariadb-0 -- \
      mysql -u root -p<root-password> -e "SELECT * FROM shop.orders;"
    ```

2. Avant la bascule, exécutez `INSERT`, `UPDATE` et `DELETE` sur la source pour
   tester le flux CDC :

    ```sql
    INSERT INTO shop.orders (customer_name, product, quantity, status)
    VALUES ('Dave', 'Mouse', 1, 'pending');
    UPDATE shop.orders SET status = 'delivered' WHERE id = 2;
    DELETE FROM shop.orders WHERE id = 1;
    ```

3. Relisez `shop.orders` sur `target-mariadb-0` après quelques secondes.

4. Confirmez que les lignes `2`, `3` et `4` correspondent exactement à la
   source.

## Retour arrière

1. Si la vérification échoue avant la bascule, gardez les applications pointées
   sur la base source.

2. Supprimez `MariaDBMigration` pour arrêter la réplication :

    ```bash
    kubectl delete mariadbmigrations -n demo mariadb-migrate
    ```

3. Si la cible est incohérente, supprimez `target-mariadb` puis recréez une
   cible propre avant de redémarrer la migration.

4. Pour nettoyer un essai complet, supprimez `target-mariadb`, `source-mariadb`,
   les secrets et l'espace de noms `demo`.

## Sections associées

- [Spécification OpsRequest et Autoscaler](../../03-reference/configuration/specification-opsrequest-et-autoscaler.md)
- [Autoscaling, recommandations, GitOps et migration](../../04-explications/analyses-internes/boucles-autoscaling-gitops-migration.md)
