# Déployer un cluster de réplication MariaDB avec MaxScale

Cette procédure déploie un cluster MariaDB `11.8.5` LTS en mode
`MariaDBReplication` avec trois réplicas MaxScale.

## Prérequis

- Disposez d'un cluster Kubernetes accessible avec `kubectl`.
- Installez l'opérateur KubeDB `v2026.11.15` dans le cluster.
- Vérifiez la présence de la version `11.8.5` dans `MariaDBVersion`.
- Vérifiez qu'une `StorageClass` dynamique est disponible.

## Consignes de sécurité

**ATTENTION :** Épinglez `spec.version` sur `"11.8.5"` LTS avec MaxScale.
Une version non prise en charge empêche le démarrage du proxy.

**ATTENTION :** N'écrivez jamais directement sur un réplica secondaire en mode
`root`.
Les écritures directes sur un réplica causent un conflit de binlog.

**ATTENTION :** Changez les identifiants par défaut `admin` / `mariadb` de
l'interface MaxScale avant toute exposition réseau.
Les identifiants par défaut donnent un accès administrateur complet.

## Étapes

### Créer l'espace de noms

1. Créez l'espace de noms isolé `demo` :

    ```bash
    kubectl create ns demo
    ```

### Déployer MariaDBReplication et MaxScale

1. Enregistrez le manifeste suivant dans le fichier `mariadb-replication.yaml` :

    ```yaml
    apiVersion: kubedb.com/v1
    kind: MariaDB
    metadata:
      name: sample-mariadb
      namespace: demo
    spec:
      version: "11.8.5"
      replicas: 3
      topology:
        mode: MariaDBReplication
        maxscale:
          replicas: 3
          enableUI: true
          storageType: Durable
          storage:
            accessModes:
              - ReadWriteOnce
            resources:
              requests:
                storage: 50Mi
      storageType: Durable
      storage:
        accessModes:
          - ReadWriteOnce
        resources:
          requests:
            storage: 1Gi
      deletionPolicy: WipeOut
    ```

2. Appliquez le manifeste dans le cluster :

    ```bash
    kubectl create -f mariadb-replication.yaml
    ```

3. Attendez que la ressource `sample-mariadb` atteigne la phase `Ready` :

    ```bash
    kubectl get mariadb -n demo sample-mariadb -o yaml
    ```

4. Vérifiez les `PetSet`, services, secrets, PVC et pods créés :

    ```bash
    kubectl get petset,svc,secret,pvc,pv,pod -n demo
    ```

**NOTE :** KubeDB crée les services `sample-mariadb`, `sample-mariadb-standby`,
`sample-mariadb-mx`, `sample-mariadb-pods` et `sample-mariadb-mx-pods`.

### Créer un utilisateur applicatif non-root

1. Ouvrez un shell sur le service primaire `sample-mariadb` :

    ```bash
    kubectl exec -it -n demo svc/sample-mariadb -- bash
    ```

2. Connectez-vous en `root` et créez l'utilisateur `testuser` :

    ```bash
    mariadb -u${MYSQL_ROOT_USERNAME} -p${MYSQL_ROOT_PASSWORD}
    ```

    ```sql
    CREATE USER 'testuser'@'%' IDENTIFIED BY 'testpassword';
    GRANT SELECT, INSERT, UPDATE, DELETE, CREATE, DROP, INDEX, ALTER,
      SHOW DATABASES ON *.* TO 'testuser'@'%' WITH GRANT OPTION;
    FLUSH PRIVILEGES;
    ```

3. Quittez le client MariaDB avec `quit;` puis le shell avec `exit`.

### Déployer un pod client pour tester MaxScale

1. Enregistrez le déploiement client dans `ubuntu.yaml` :

    ```yaml
    apiVersion: apps/v1
    kind: Deployment
    metadata:
      labels:
        app: ubuntu
      name: ubuntu
      namespace: demo
    spec:
      replicas: 1
      selector:
        matchLabels:
          app: ubuntu
      strategy: {}
      template:
        metadata:
          labels:
            app: ubuntu
        spec:
          containers:
            - image: ubuntu
              imagePullPolicy: IfNotPresent
              name: ubuntu
              command: ["/bin/sleep", "3650d"]
              resources: {}
    ```

2. Appliquez `ubuntu.yaml` et installez `mariadb-client` dans le pod :

    ```bash
    kubectl apply -f ubuntu.yaml
    kubectl exec -it -n demo deploy/ubuntu -- bash
    apt update && apt install mariadb-client -y
    ```

### Ouvrir le tableau de bord web MaxScale

1. Redirigez le port `8989` du service `sample-mariadb-mx` vers votre poste :

    ```bash
    kubectl port-forward -n demo service/sample-mariadb-mx 8989:8989
    ```

2. Ouvrez `http://127.0.0.1:8989` dans un navigateur.

3. Connectez-vous avec l'utilisateur `admin` et le mot de passe `mariadb`.

![Tableau de bord web MaxScale](../../assets/screenshots/maxscale-homepage.png)

## Vérification

### Vérifier la topologie avec maxctrl

1. Exécutez `maxctrl list servers` dans le service `sample-mariadb-mx` :

    ```bash
    kubectl exec -it -n demo svc/sample-mariadb-mx -- maxctrl list servers
    ```

2. Confirmez un serveur `Master, Running` et deux serveurs `Slave, Running`.

3. Vérifiez que la colonne `GTID` affiche la même position sur les trois nœuds.

### Vérifier la réplication et le routage lecture-écriture

1. Testez la connexion de `testuser` sur le primaire et sur le secondaire :

    ```bash
    kubectl exec -it -n demo svc/sample-mariadb -- \
      mariadb -utestuser -ptestpassword -e "SELECT 1;"
    kubectl exec -it -n demo svc/sample-mariadb-standby -- \
      mariadb -utestuser -ptestpassword -e "SELECT 1;"
    ```

2. Connectez-vous au proxy MaxScale depuis le pod `ubuntu` :

    ```bash
    mariadb -utestuser -ptestpassword -hsample-mariadb-mx.demo -P3306
    ```

3. Créez la base `playground`, la table `equipment` et une ligne de test :

    ```sql
    CREATE DATABASE playground;
    CREATE TABLE playground.equipment (
      id INT NOT NULL AUTO_INCREMENT,
      type VARCHAR(50),
      quant INT,
      color VARCHAR(25),
      PRIMARY KEY (id)
    );
    INSERT INTO playground.equipment (type, quant, color)
    VALUES ('slide', 2, 'blue');
    SELECT * FROM playground.equipment;
    ```

4. Vérifiez que les lectures s'exécutent sur les réplicas secondaires :

    ```sql
    SELECT NOW(), @@hostname;
    ```

5. Vérifiez que toutes les écritures s'exécutent uniquement sur le primaire :

    ```sql
    CREATE DATABASE IF NOT EXISTS test_db;
    CREATE TABLE test_db.t1 (id INT, hostname VARCHAR(100));
    INSERT INTO test_db.t1 (id, hostname) VALUES (1, @@hostname);
    INSERT INTO test_db.t1 (id, hostname) VALUES (2, @@hostname);
    SELECT * FROM test_db.t1;
    ```

6. Confirmez que toutes les lignes de `test_db.t1` portent le nom du primaire.

### Tester le basculement automatique du primaire

1. Supprimez le pod primaire actuel `sample-mariadb-0` :

    ```bash
    kubectl delete pod -n demo sample-mariadb-0
    ```

2. Vérifiez la promotion immédiate d'un nouveau primaire dans MaxScale :

    ```bash
    kubectl exec -it -n demo svc/sample-mariadb-mx -- maxctrl list servers
    ```

3. Attendez le retour de `sample-mariadb-0` à l'état `Slave, Running`.

4. Vérifiez la présence de la ligne `slide` sur `sample-mariadb-0`.

## Retour arrière

1. Supprimez la ressource `MariaDB` dans l'espace de noms `demo` :

    ```bash
    kubectl delete mariadb.kubedb.com -n demo sample-mariadb
    ```

2. Supprimez le déploiement de test `ubuntu` et l'espace de noms `demo` :

    ```bash
    kubectl delete -n demo deployment.apps/ubuntu
    kubectl delete ns demo
    ```

## Sections associées

- [Catalogue des CRD et versions MariaDB](../../03-reference/architecture-specs/matrice-crd-et-catalogue-versions.md)
- [Référence CLI kubectl, Helm et maxctrl](../../03-reference/cli-et-scripts/reference-kubectl-helm-maxctrl.md)
- [ADR-001 : topologie et épinglage de version](../../04-explications/decisions-architecture/adr-001-topologie-clustering-et-epinglage-lts.md)
- [Runbook de basculement et reprise MariaDB](../gestion-incidents/gerer-basculement-et-reprise-sinistre.md)
