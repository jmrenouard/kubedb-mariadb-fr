# Créer votre première branche MariaDB avec KubeDB Courier

**Objectif pédagogique :** Cloner un cluster MariaDB 12.3.2 Galera d'un espace
de noms à un autre avec `courier.kubedb.com/v1alpha1` `Branch` et vérifier
l'isolation des écritures.

**AVERTISSEMENT :** Exécutez cette leçon uniquement dans un cluster Kubernetes
de laboratoire équipé de Ceph RBD. Ne lancez pas ces tests en production.

## Prérequis

Vérifiez les éléments suivants dans votre cluster de laboratoire :

- KubeDB v2026.11.15 et KubeDB Courier installés avec la CRD `Branch` active.
- Une `StorageClass` Ceph RBD (`ceph-rbd`) prenant en charge le clonage
  copy-on-write et une `VolumeSnapshotClass` compatible.
- La version MariaDB `12.3.2` présente dans le catalogue `MariaDBVersion`.
- Un compte `kubectl` autorisé à créer des bases `MariaDB` et des objets
  `Branch` dans les espaces de noms `demo` et `dev`.

## Ce que vous allez construire

À l'issue de ce laboratoire, vous aurez validé quatre opérations :

1. Déployé un cluster source Galera `mariadb-source` (`12.3.2`) dans `demo` avec
   5 clients dans `branchdb.customers`.
2. Créé une branche indépendante `mariadb-dev` dans `dev` via un instantané CSI
   copy-on-write (`MODE: Local`).
3. Modifié séparément la branche et la source pour confirmer leur isolement
   complet en lecture et écriture.
4. Supprimé la branche puis la source proprement grâce à `deletionPolicy`.

### Clonage copy-on-write inter-espaces de noms

```mermaid
flowchart LR
    SRC["demo/mariadb-source (Galera 12.3.2)"] --> BR["Branch demo/mariadb-dev (Local)"]
    BR --> SNAP["Instantané CSI Ceph RBD"]
    SNAP --> IMP["Import d'instantané dans dev"]
    IMP --> PVC["PVC copy-on-write (ceph-rbd)"]
    PVC --> TGT["dev/mariadb-dev (Base indépendante)"]
```

![Clonage copy-on-write inter-espaces de noms diagram 1](../assets/diagrams/01-tutoriels-05-creer-branche-mariadb-courier-d1.png)

## Étape 1 : Créer les espaces de noms et la base source

Créez les espaces de noms `demo` (source) et `dev` (cible) :

```bash
kubectl create namespace demo
kubectl create namespace dev
```

Enregistrez ce manifeste dans `source-mariadb.yaml` pour déployer le cluster
Galera `mariadb-source` à 3 nœuds :

```yaml
apiVersion: kubedb.com/v1
kind: MariaDB
metadata:
  name: mariadb-source
  namespace: demo
spec:
  version: "12.3.2"
  replicas: 3
  topology:
    mode: GaleraCluster
  storageType: Durable
  storage:
    storageClassName: ceph-rbd
    accessModes:
      - ReadWriteOnce
    resources:
      requests:
        storage: 2Gi
  deletionPolicy: WipeOut
```

Appliquez le manifeste, attendez la phase `Ready`, puis récupérez le mot de
passe `root` de la source :

```bash
kubectl apply -f source-mariadb.yaml
kubectl -n demo wait mariadb/mariadb-source \
  --for=jsonpath='{.status.phase}'=Ready --timeout=15m

kubectl -n demo get mariadb mariadb-source \
  -o jsonpath='{.spec.authSecret.name}{"\n"}'
kubectl -n demo get secret mariadb-source-auth \
  -o jsonpath='{.data.password}' | base64 -d
echo ""
```

## Étape 2 : Charger les données initiales sur la source

Ouvrez un shell dans `mariadb-source-0` et créez la table `branchdb.customers`
contenant 5 enregistrements :

```bash
kubectl -n demo exec -it mariadb-source-0 -c mariadb -- bash
mariadb -u root -p
```

Exécutez les requêtes SQL suivantes :

```sql
CREATE DATABASE branchdb;
USE branchdb;

CREATE TABLE customers (
    id integer PRIMARY KEY,
    full_name varchar(100) NOT NULL,
    email varchar(255) NOT NULL
);
INSERT INTO customers (id, full_name, email) VALUES
    (1, 'Customer 1', 'customer1@example.com'),
    (2, 'Customer 2', 'customer2@example.com'),
    (3, 'Customer 3', 'customer3@example.com'),
    (4, 'Customer 4', 'customer4@example.com'),
    (5, 'Customer 5', 'customer5@example.com');
SELECT * FROM customers ORDER BY id;
```

Résultat attendu :

```text
+----+------------+-----------------------+
| id | full_name  | email                 |
+----+------------+-----------------------+
|  1 | Customer 1 | customer1@example.com |
|  2 | Customer 2 | customer2@example.com |
|  3 | Customer 3 | customer3@example.com |
|  4 | Customer 4 | customer4@example.com |
|  5 | Customer 5 | customer5@example.com |
+----+------------+-----------------------+
5 rows in set
```

Quittez `mariadb` avec `\q` puis sortez du pod avec `exit`.

## Étape 3 : Créer la ressource Branch

Enregistrez ce manifeste dans `branch-same-cluster.yaml` :

```yaml
apiVersion: courier.kubedb.com/v1alpha1
kind: Branch
metadata:
  name: mariadb-dev
  namespace: demo
spec:
  source:
    databaseRef:
      apiGroup: kubedb.com
      kind: MariaDB
      name: mariadb-source
    namespace: demo
  target:
    namespace: dev
    name: mariadb-dev
    storageClassName: ceph-rbd
    resources:
      requests:
        cpu: 500m
        memory: 1Gi
  deletionPolicy: Delete
```

L'absence de `spec.target.clusterName` sélectionne le mode `Local` sur le même
cluster. Courier importe l'instantané dans `dev` puis provisionne les PVC
cibles.

Appliquez le manifeste et attendez que la ressource `Branch` atteigne `Ready` :

```bash
kubectl apply -f branch-same-cluster.yaml
kubectl -n demo wait branch/mariadb-dev \
  --for=jsonpath='{.status.phase}'=Ready --timeout=15m
kubectl -n demo get branch mariadb-dev
```

Résultat attendu :

```text
NAME          PHASE   MODE    TARGET        FRESHNESS   AGE
mariadb-dev   Ready   Local   mariadb-dev   2s          3m
```

Inspectez les ressources créées dans l'espace de noms cible `dev` :

```bash
kubectl -n dev get mariadb mariadb-dev
kubectl -n dev get pvc,volumesnapshot
```

## Étape 4 : Vérifier les données copiées et l'isolation des écritures

Récupérez le mot de passe de la branche `mariadb-dev` :

```bash
kubectl -n dev get secret mariadb-dev-auth \
  -o jsonpath='{.data.password}' | base64 -d
echo ""
```

Connectez-vous à `mariadb-dev-0`, vérifiez les 5 lignes copiées, puis modifiez
le client `5` uniquement sur la branche :

```bash
kubectl -n dev exec -it mariadb-dev-0 -c mariadb -- bash
mariadb -u root -p branchdb
```

```sql
SELECT * FROM customers ORDER BY id;
UPDATE customers SET full_name = 'Branch-only Customer 5' WHERE id = 5;
```

Quittez avec `\q` et `exit`. Connectez-vous ensuite à `mariadb-source-0` pour
modifier le client `1` sur la source et inspecter la table :

```bash
kubectl -n demo exec -it mariadb-source-0 -c mariadb -- bash
mariadb -u root -p branchdb
```

```sql
UPDATE customers SET full_name = 'Updated Customer 1' WHERE id = 1;
SELECT * FROM customers ORDER BY id;
```

Résultat attendu sur la source :

```text
+----+--------------------+-----------------------+
| id | full_name          | email                 |
+----+--------------------+-----------------------+
|  1 | Updated Customer 1 | customer1@example.com |
|  2 | Customer 2         | customer2@example.com |
|  3 | Customer 3         | customer3@example.com |
|  4 | Customer 4         | customer4@example.com |
|  5 | Customer 5         | customer5@example.com |
+----+--------------------+-----------------------+
5 rows in set
```

Le client `5` reste inchangé sur la source. Reconnectez-vous à `mariadb-dev-0`
et lancez `SELECT * FROM customers ORDER BY id;` :

```text
+----+------------------------+-----------------------+
| id | full_name              | email                 |
+----+------------------------+-----------------------+
|  1 | Customer 1             | customer1@example.com |
|  2 | Customer 2             | customer2@example.com |
|  3 | Customer 3             | customer3@example.com |
|  4 | Customer 4             | customer4@example.com |
|  5 | Branch-only Customer 5 | customer5@example.com |
+----+------------------------+-----------------------+
5 rows in set
```

La source et la branche évoluent de manière totalement indépendante.

## Étape 5 : Nettoyer la branche et la source

Supprimez d'abord l'objet `Branch` et vérifiez le retrait automatique des
ressources cibles grâce à `deletionPolicy: Delete` :

```bash
kubectl -n demo delete branch mariadb-dev --wait=true --timeout=15m
kubectl -n dev get mariadb,pvc,volumesnapshot
```

Supprimez ensuite la base source et les espaces de noms de test :

```bash
kubectl -n demo delete mariadb mariadb-source --wait=true --timeout=15m
kubectl delete namespace demo dev
```

## Prochaines étapes

| Objectif | Page |
| :--- | :--- |
| Automatiser les rafraîchissements et le multi-cluster | [Créer et rafraîchir des branches MariaDB](../02-guides-pratiques/exploitation/creer-et-rafraichir-branches-mariadb.md) |
| Isoler les mots de passe et anonymiser les données PII | [Réinitialiser le mot de passe et exécuter les post-actions](../02-guides-pratiques/securite/isoler-identifiants-branche-et-post-actions.md) |
| Parcourir tous les guides pratiques | [Guides pratiques](../02-guides-pratiques/index.md) |
| Consulter la spécification complète de la CRD `Branch` | [Spécification de la CRD Branch](../03-reference/configuration/specification-crd-branch.md) |
| Accéder à toute la référence technique | [Référence technique](../03-reference/index.md) |
| Comprendre les modes `Local` et `Initiator`/`Creator` | [Architecture sauvegarde, PITR et branchement](../04-explications/vue-architecture/architecture-sauvegarde-pitr-branching.md) |
| Explorer toutes les explications | [Explications](../04-explications/index.md) |
