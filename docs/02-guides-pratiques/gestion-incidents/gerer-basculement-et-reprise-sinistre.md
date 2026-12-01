# Runbook : gérer le basculement et la reprise après sinistre MariaDB

Ce runbook d'astreinte couvre la détection de panne et le basculement MaxScale
sur MariaDB `11.8.5` LTS.
Il traite aussi la reprise de quorum Galera `12.3.2`.

## Prérequis

- Disposez d'un accès `kubectl` sur l'espace de noms cible (`demo`).
- Vérifiez la présence du cluster `ha-mariadb` (`11.8.5` LTS en mode
  `MariaDBReplication`) ou d'un cluster Galera `12.3.2`.
- Disposez d'un utilisateur non-root applicatif (`testuser`) pour les tests de
  lecture et d'écriture.

## Consignes de sécurité

**ATTENTION :** N'exécutez aucune écriture directe sur un réplica secondaire
avec le compte `root`.
Une écriture sur un secondaire crée un conflit de binlog et casse la
réplication.

**ATTENTION :** Ne supprimez pas en même temps tous les pods d'un cluster en
production hors fenêtre de reprise validée.
Une perte complète coupe les connexions jusqu'au redémarrage des pods.

## Étapes

### Identifier l'état du cluster et le primaire actif

1. Vérifiez la phase `MariaDB`, les `PetSet` et les pods dans `demo` :

    ```bash
    kubectl get mariadb,petset,pods -n demo
    ```

2. Affichez les rôles `kubedb.com/role` de chaque pod MariaDB :

    ```bash
    kubectl get pods -n demo --show-labels | grep role
    ```

3. Lancez une surveillance continue des rôles dans un second terminal :

    ```bash
    watch -n 2 "kubectl get pods -n demo \
      -o jsonpath='{range .items[*]}{.metadata.name} {.metadata.labels.kubedb\\.com/role}{\"\\n\"}{end}'"
    ```

4. Vérifiez l'état des serveurs et les positions GTID dans MaxScale :

    ```bash
    kubectl exec -it -n demo svc/ha-mariadb-mx -- maxctrl list servers
    ```

### Déployer le cluster de validation de basculement (si absent)

1. Si aucun cluster de test n'existe, créez `demo` et appliquez
   `ha-mariadb.yaml` en version `11.8.5` LTS :

    ```bash
    kubectl create ns demo
    ```

    ```yaml
    apiVersion: kubedb.com/v1
    kind: MariaDB
    metadata:
      name: ha-mariadb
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

2. Créez l'utilisateur `testuser` et la base `playground` sur le primaire :

    ```bash
    kubectl exec -it -n demo svc/ha-mariadb -- \
      mariadb -u${MYSQL_ROOT_USERNAME} -p${MYSQL_ROOT_PASSWORD} -e \
      "CREATE USER 'testuser'@'%' IDENTIFIED BY 'testpassword';
       GRANT SELECT, INSERT, UPDATE, DELETE, CREATE, DROP, INDEX, ALTER,
       SHOW DATABASES ON *.* TO 'testuser'@'%' WITH GRANT OPTION;
       FLUSH PRIVILEGES;
       CREATE DATABASE playground;"
    ```

### Traiter les 4 scénarios de panne MaxScale

1. **Panne du primaire seul :** si `ha-mariadb-0` tombe, vérifiez la promotion
   immédiate de `ha-mariadb-1` en `Master` :

    ```bash
    kubectl delete pods -n demo ha-mariadb-0
    ```

2. Attendez que `ha-mariadb-0` revienne automatiquement avec le rôle `Slave`.

3. **Panne du primaire et d'un secondaire :** si `ha-mariadb-1` et
   `ha-mariadb-2` tombent ensemble, vérifiez que `ha-mariadb-0` devient
   `Master` :

    ```bash
    kubectl delete pods -n demo ha-mariadb-1 ha-mariadb-2
    ```

4. Attendez `10` à `30` secondes le retour des deux pods en rôle `Slave`.

5. **Panne des deux secondaires :** si tous les secondaires tombent, confirmez
   que le primaire reste actif pendant le redémarrage des secondaires.

6. **Perte complète des pods MariaDB :** si tous les pods MariaDB tombent,
   attendez `20` à `30` secondes leur redémarrage complet :

    ```bash
    kubectl delete pods -n demo ha-mariadb-0 ha-mariadb-1 ha-mariadb-2
    ```

7. Si un pod reste bloqué en `CrashLoopBackOff`, examinez ses journaux et ses
   événements Kubernetes avant toute action corrective :

    ```bash
    kubectl describe pod -n demo ha-mariadb-0
    kubectl logs -n demo ha-mariadb-0 -c mariadb --previous
    ```

### Traiter une perte de nœud ou de quorum Galera (12.3.2)

1. Sur un cluster Galera `12.3.2`, vérifiez `wsrep_cluster_size` et
   `wsrep_cluster_status` sur un pod actif :

    ```bash
    kubectl exec -it -n demo sample-mariadb-0 -- \
      mariadb -u${MYSQL_ROOT_USERNAME} -p${MYSQL_ROOT_PASSWORD} -e \
      "SHOW STATUS LIKE 'wsrep_cluster_size';
       SHOW STATUS LIKE 'wsrep_cluster_status';"
    ```

2. Si un seul pod manque sur trois, attendez sa réintégration automatique par
   IST ou SST.

3. Si `wsrep_cluster_status` affiche `non-Primary`, vérifiez l'état réseau des
   pods et attendez la reprise du quorum majoritaire.

4. Si tous les pods Galera tombent, vérifiez les PVC puis exécutez `Restart` ou
   restaurez avec KubeStash.

## Vérification

1. Vérifiez dans MaxScale un `Master, Running`, deux `Slave, Running` et des
   `GTID` identiques :

    ```bash
    kubectl exec -it -n demo svc/ha-mariadb-mx -- maxctrl list servers
    ```

2. Identifiez le pod primaire courant et créez une base de test `playground2` :

    ```bash
    MASTER_POD=$(kubectl get pods -n demo --show-labels | \
      grep Master | awk '{ print $1 }')
    kubectl exec -it -n demo "$MASTER_POD" -- \
      mariadb -utestuser -ptestpassword -e "CREATE DATABASE IF NOT EXISTS playground2;"
    ```

3. Vérifiez que la base `playground2` apparaît sur chaque pod `Slave` :

    ```bash
    kubectl exec -it -n demo svc/ha-mariadb-standby -- \
      mariadb -utestuser -ptestpassword -e "SHOW DATABASES;"
    ```

4. Sur un cluster Galera `12.3.2`, confirmez `wsrep_cluster_status = Primary` et
   `wsrep_cluster_size = 3`.

## Retour arrière

1. Si un basculement manuel ou une maintenance dégrade le service, annulez le
   changement récent et vérifiez les événements du cluster :

    ```bash
    kubectl get events -n demo --sort-by='.lastTimestamp'
    ```

2. Si un réplica présente une divergence de binlog, supprimez le pod défectueux
   pour forcer une resynchronisation propre.

3. Pour nettoyer l'environnement de test après un exercice de reprise :

    ```bash
    kubectl delete mariadb -n demo ha-mariadb
    kubectl delete ns demo
    ```

## Sections associées

- [Phases de statut et matrice d'alertes](../../03-reference/codes-erreurs/matrice-phases-et-erreurs.md)
- [Référence CLI kubectl, Helm et maxctrl](../../03-reference/cli-et-scripts/reference-kubectl-helm-maxctrl.md)
- [Topologies de clustering et distribuées](../../04-explications/vue-architecture/topologies-clustering-et-distribue.md)
