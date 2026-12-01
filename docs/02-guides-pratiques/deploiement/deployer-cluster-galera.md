# Déployer un cluster MariaDB Galera

Cette procédure déploie un cluster MariaDB `12.3.2` Galera à trois nœuds avec
KubeDB.

## Prérequis

- Disposez d'un cluster Kubernetes accessible avec `kubectl`.
- Installez l'opérateur KubeDB `v2026.11.15` dans le cluster.
- Vérifiez la disponibilité de la `StorageClass` nommée `standard`.
- Vérifiez la présence de la version `12.3.2` dans `MariaDBVersion`.

## Consignes de sécurité

**ATTENTION :** Ne définissez pas `deletionPolicy: WipeOut` en production.
Cette politique supprime les volumes persistants et détruit toutes les données.

**ATTENTION :** Ne déployez pas un nombre pair de réplicas Galera.
Un cluster à deux nœuds perd son quorum lors de la perte d'un pod.

## Étapes

### Créer l'espace de noms

1. Créez l'espace de noms isolé `demo` avec `kubectl` :

    ```bash
    kubectl create ns demo
    ```

### Appliquer le manifeste Galera

1. Enregistrez le manifeste suivant dans le fichier `galera-cluster.yaml` :

    ```yaml
    apiVersion: kubedb.com/v1
    kind: MariaDB
    metadata:
      name: sample-mariadb
      namespace: demo
    spec:
      version: "12.3.2"
      replicas: 3
      topology:
        mode: GaleraCluster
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

2. Appliquez le manifeste dans l'espace de noms `demo` :

    ```bash
    kubectl create -f galera-cluster.yaml
    ```

**NOTE :** L'opérateur KubeDB crée un `PetSet`, le service `sample-mariadb` et
le service headless `sample-mariadb-pods`.

### Surveiller le provisionnement

1. Attendez que la ressource `MariaDB` affiche la phase `Ready` :

    ```bash
    kubectl get mariadb -n demo sample-mariadb -o yaml
    ```

2. Listez les objets créés dans l'espace de noms `demo` :

    ```bash
    kubectl get petset,svc,secret,pvc,pv,pod -n demo
    ```

3. Vérifiez que trois pods `sample-mariadb-0` à `sample-mariadb-2` sont actifs.

## Vérification

### Vérifier la taille du cluster Galera

1. Ouvrez un shell dans le pod `sample-mariadb-0` :

    ```bash
    kubectl exec -it -n demo sample-mariadb-0 -- bash
    ```

2. Connectez-vous au client MariaDB avec les variables d'environnement :

    ```bash
    mariadb -u${MYSQL_ROOT_USERNAME} -p${MYSQL_ROOT_PASSWORD}
    ```

3. Vérifiez la connectivité et la taille du cluster Galera :

    ```sql
    SELECT 1;
    SHOW STATUS LIKE 'wsrep_cluster_size';
    ```

4. Confirmez que `wsrep_cluster_size` retourne la valeur `3`.

5. Répétez `SELECT 1;` sur `sample-mariadb-1` et `sample-mariadb-2`.

### Vérifier la réplication multi-primaire

1. Dans `sample-mariadb-0`, créez une base, une table et une ligne de test :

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

2. Connectez-vous à `sample-mariadb-1`, lisez la table et ajoutez une ligne :

    ```bash
    kubectl exec -it -n demo sample-mariadb-1 -- bash
    mariadb -u${MYSQL_ROOT_USERNAME} -p${MYSQL_ROOT_PASSWORD}
    ```

    ```sql
    SELECT * FROM playground.equipment;
    INSERT INTO playground.equipment (type, quant, color)
    VALUES ('slide', 4, 'red');
    SELECT * FROM playground.equipment;
    ```

3. Connectez-vous à `sample-mariadb-2`, ajoutez une ligne puis lisez trois
   lignes :

    ```bash
    kubectl exec -it -n demo sample-mariadb-2 -- bash
    mariadb -u${MYSQL_ROOT_USERNAME} -p${MYSQL_ROOT_PASSWORD}
    ```

    ```sql
    INSERT INTO playground.equipment (type, quant, color)
    VALUES ('slide', 4, 'red');
    SELECT * FROM playground.equipment;
    ```

### Vérifier la réintégration automatique d'un nœud

1. Supprimez le pod `sample-mariadb-0` pour tester la reprise :

    ```bash
    kubectl delete pod -n demo sample-mariadb-0
    ```

2. Attendez que `sample-mariadb-0` revienne à l'état `1/1 Running`.

3. Connectez-vous à `sample-mariadb-0` et vérifiez les données et le quorum :

    ```sql
    SELECT * FROM playground.equipment;
    SHOW STATUS LIKE 'wsrep_cluster_size';
    ```

4. Confirmez la présence des trois lignes et la valeur `wsrep_cluster_size = 3`.

## Retour arrière

1. Si le cluster échoue, supprimez la ressource `MariaDB` :

    ```bash
    kubectl delete mariadb -n demo sample-mariadb
    ```

2. Supprimez l'espace de noms `demo` après le retrait des pods :

    ```bash
    kubectl delete ns demo
    ```

3. Si une `StorageClass` bloque le provisionnement, corrigez `storageClassName`
   avant de redéployer.

## Sections associées

- [Spécification MariaDB et AppBinding](../../03-reference/configuration/specification-mariadb-et-appbinding.md)
- [Topologies de clustering et distribuées](../../04-explications/vue-architecture/topologies-clustering-et-distribue.md)
- [Mettre à l'échelle horizontalement un cluster](../exploitation/mettre-a-lechelle-horizontalement.md)
