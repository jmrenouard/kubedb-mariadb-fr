# Déployer un laboratoire Galera MariaDB 12.3.2 à 3 nœuds

**Objectif pédagogique :** Déployer un cluster MariaDB 12.3.2 Galera à
3 nœuds, écrire sur plusieurs membres et vérifier la reprise d'un pod.

**AVERTISSEMENT :** Exécutez cette leçon uniquement dans un cluster Kubernetes
de bac à sable isolé. Ne lancez pas ces tests en production.

## Prérequis

Vérifiez que votre poste de travail dispose des éléments suivants :

- Un cluster Kubernetes local (`kind` ou `minikube`) avec 4 Go de RAM libre.
- L'opérateur KubeDB v2026.11.15 installé et `kubectl` configuré.
- Une classe de stockage dynamique (`standard` ou équivalent).

## Ce que vous allez construire

À la fin de ce laboratoire, vous aurez validé quatre comportements Galera :

1. Provisionné un cluster multi-primaire `GaleraCluster` de 3 réplicas.
2. Vérifié la taille du quorum avec la variable `wsrep_cluster_size`.
3. Inséré des lignes sur les 3 nœuds et observé la réplication synchrone.
4. Supprimé un pod pour observer sa réintégration automatique dans le cluster.

### Réplication synchrone multi-primaire du laboratoire

```mermaid
flowchart TB
    C["Client SQL (kubectl exec)"] --> N0["sample-mariadb-0 (Primaire)"]
    C --> N1["sample-mariadb-1 (Primaire)"]
    C --> N2["sample-mariadb-2 (Primaire)"]
    N0 <-->|"Réplication wsrep"| N1
    N1 <-->|"Réplication wsrep"| N2
    N2 <-->|"Réplication wsrep"| N0
    SVC["Service sample-mariadb (3306)"] --> N0
    SVC --> N1
    SVC --> N2
```

![Réplication synchrone multi-primaire du laboratoire diagram 1](../assets/diagrams/01-tutoriels-02-deployer-cluster-galera-bac-a-sable-d1.png)

## Étape 1 : Créer l'espace de noms et déployer le cluster

Créez l'espace de noms isolé `demo` :

```bash
kubectl create ns demo
```

Enregistrez ce manifeste dans `galera-sandbox.yaml` puis créez la ressource :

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

```bash
kubectl apply -f galera-sandbox.yaml
kubectl wait -n demo mariadb/sample-mariadb \
  --for=jsonpath='{.status.phase}'=Ready --timeout=10m
```

Inspectez les pods, les PVC et les services créés par l'opérateur :

```bash
kubectl get petset,pod,pvc,svc -n demo
```

Résultat attendu :

```text
NAME                                          READY   AGE
petset.apps.k8s.appscode.com/sample-mariadb   3/3     2m

NAME                   READY   STATUS    RESTARTS   AGE
pod/sample-mariadb-0   1/1     Running   0          2m
pod/sample-mariadb-1   1/1     Running   0          2m
pod/sample-mariadb-2   1/1     Running   0          2m

NAME                                          STATUS   CAPACITY   STORAGECLASS   AGE
persistentvolumeclaim/data-sample-mariadb-0   Bound    1Gi        standard       2m
persistentvolumeclaim/data-sample-mariadb-1   Bound    1Gi        standard       2m
persistentvolumeclaim/data-sample-mariadb-2   Bound    1Gi        standard       2m

NAME                          TYPE        CLUSTER-IP     PORT(S)    AGE
service/sample-mariadb        ClusterIP   10.97.162.171  3306/TCP   2m
service/sample-mariadb-pods   ClusterIP   None           3306/TCP   2m
```

## Étape 2 : Vérifier le statut du quorum Galera

Connectez-vous au premier pod et contrôlez la variable `wsrep_cluster_size` :

```bash
# Query Galera quorum size on pod 0
kubectl exec -it -n demo sample-mariadb-0 -- \
  bash -c 'mariadb -u"${MYSQL_ROOT_USERNAME}" -p"${MYSQL_ROOT_PASSWORD}" \
  -e "SHOW STATUS LIKE '\''wsrep_cluster_size'\'';"'
```

Résultat attendu :

```text
+--------------------+-------+
| Variable_name      | Value |
+--------------------+-------+
| wsrep_cluster_size | 3     |
+--------------------+-------+
```

Les trois membres participent au quorum Galera et acceptent les requêtes.

## Étape 3 : Tester les écritures multi-primaires

Créez la base `playground` et insérez une ligne depuis `sample-mariadb-0` :

```bash
kubectl exec -it -n demo sample-mariadb-0 -- bash -c '
mariadb -u"${MYSQL_ROOT_USERNAME}" -p"${MYSQL_ROOT_PASSWORD}" <<SQL
CREATE DATABASE playground;
CREATE TABLE playground.equipment (
  id INT NOT NULL AUTO_INCREMENT,
  type VARCHAR(50),
  quant INT,
  color VARCHAR(25),
  PRIMARY KEY (id)
);
INSERT INTO playground.equipment (type, quant, color)
VALUES ("slide", 2, "blue");
SELECT * FROM playground.equipment;
SQL'
```

Résultat attendu :

```text
+----+-------+-------+-------+
| id | type  | quant | color |
+----+-------+-------+-------+
|  1 | slide |     2 | blue  |
+----+-------+-------+-------+
```

Lisez puis insérez une deuxième ligne depuis `sample-mariadb-1` :

```bash
kubectl exec -it -n demo sample-mariadb-1 -- bash -c '
mariadb -u"${MYSQL_ROOT_USERNAME}" -p"${MYSQL_ROOT_PASSWORD}" <<SQL
INSERT INTO playground.equipment (type, quant, color)
VALUES ("slide", 4, "red");
SELECT * FROM playground.equipment;
SQL'
```

Insérez une troisième ligne depuis `sample-mariadb-2` et lisez toute la table :

```bash
kubectl exec -it -n demo sample-mariadb-2 -- bash -c '
mariadb -u"${MYSQL_ROOT_USERNAME}" -p"${MYSQL_ROOT_PASSWORD}" <<SQL
INSERT INTO playground.equipment (type, quant, color)
VALUES ("slide", 4, "red");
SELECT * FROM playground.equipment;
SQL'
```

Résultat attendu :

```text
+----+-------+-------+-------+
| id | type  | quant | color |
+----+-------+-------+-------+
|  1 | slide |     2 | blue  |
|  5 | slide |     4 | red   |
|  6 | slide |     4 | red   |
+----+-------+-------+-------+
```

Les incréments d'identifiant reflètent la gestion automatique des clés
auto-incrémentées en mode Galera multi-primaire.

## Étape 4 : Simuler la perte et le retour d'un nœud

Supprimez le pod `sample-mariadb-0` et attendez sa recréation par Kubernetes :

```bash
kubectl delete pod -n demo sample-mariadb-0
kubectl wait -n demo pod/sample-mariadb-0 --for=condition=Ready --timeout=5m
```

Vérifiez que le pod réintégré contient bien les 3 lignes et le quorum complet :

```bash
kubectl exec -it -n demo sample-mariadb-0 -- bash -c '
mariadb -u"${MYSQL_ROOT_USERNAME}" -p"${MYSQL_ROOT_PASSWORD}" \
  -e "SELECT * FROM playground.equipment; SHOW STATUS LIKE '\''wsrep_cluster_size'\'';"'
```

Résultat attendu :

```text
+----+-------+-------+-------+
| id | type  | quant | color |
+----+-------+-------+-------+
|  1 | slide |     2 | blue  |
|  5 | slide |     4 | red   |
|  6 | slide |     4 | red   |
+----+-------+-------+-------+
+--------------------+-------+
| Variable_name      | Value |
+--------------------+-------+
| wsrep_cluster_size | 3     |
+--------------------+-------+
```

## Étape 5 : Nettoyer l'environnement

Supprimez la ressource MariaDB et l'espace de noms `demo` :

```bash
kubectl delete mariadb -n demo sample-mariadb
kubectl delete ns demo
```

Résultat attendu :

```text
mariadb.kubedb.com "sample-mariadb" deleted
namespace "demo" deleted
```

## Prochaines étapes

| Objectif | Page |
| :--- | :--- |
| Découvrir les sauvegardes et la reprise PITR | [Laboratoire sauvegarde et reprise PITR](03-sauvegarde-et-pitr-bac-a-sable.md) |
| Appliquer la procédure de déploiement Galera | [Déployer un cluster MariaDB Galera](../02-guides-pratiques/deploiement/deployer-cluster-galera.md) |
| Parcourir les guides d'exploitation | [Guides pratiques](../02-guides-pratiques/index.md) |
| Vérifier tous les champs de la CRD `MariaDB` | [Spécification MariaDB et AppBinding](../03-reference/configuration/specification-mariadb-et-appbinding.md) |
| Consulter toute la référence | [Référence technique](../03-reference/index.md) |
| Étudier les topologies haute disponibilité | [Topologies de clustering et déploiement](../04-explications/vue-architecture/topologies-clustering-et-distribue.md) |
| Explorer toutes les explications | [Explications](../04-explications/index.md) |
