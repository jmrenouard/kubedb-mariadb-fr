# Démarrage rapide : déployer MariaDB 12.3.2 autonome en bac à sable

**Objectif pédagogique :** Déployer une base MariaDB 12.3.2 autonome avec
KubeDB, exécuter des requêtes SQL et tester son cycle de vie.

**AVERTISSEMENT :** Exécutez cette leçon uniquement dans un cluster Kubernetes
local isolé. Ne lancez jamais ces commandes en production.

![Cycle de vie MariaDB](../assets/architecture/mariadb-lifecycle.png)

## Prérequis

Vérifiez la disponibilité des composants suivants sur votre poste :

- Un cluster Kubernetes local (`kind` ou `minikube`) et `kubectl` configuré.
- L'opérateur KubeDB v2026.11.15 et son CLI installés dans le cluster.
- Une classe de stockage (`StorageClass`) active dans le cluster.

## Ce que vous allez construire

Au terme de ce tutoriel, vous aurez réalisé quatre étapes clés :

1. Consulté les 15 entrées du catalogue `MariaDBVersion` jusqu'à `12.3.2`.
2. Déployé une instance MariaDB `12.3.2` autonome dans l'espace de noms `demo`.
3. Ouvert une session `mariadb` avec le secret généré automatiquement.
4. Testé les politiques de suppression et nettoyé complètement le bac à sable.

### Flux de réconciliation du bac à sable

```mermaid
flowchart LR
    U["Manifeste MariaDB (v1)"] --> OP["Opérateur KubeDB"]
    OP --> PS["PetSet et Pod (12.3.2)"]
    OP --> SVC["Services (3306 et pods)"]
    OP --> SEC["Secret d'authentification"]
    OP --> AB["Objet AppBinding"]
    PS --> PVC["Volume persistant (1Gi)"]
```

![Flux de réconciliation du bac à sable diagram 1](../assets/diagrams/01-tutoriels-01-demarrage-rapide-mariadb-autonome-d1.png)

## Étape 1 : Préparer l'espace de noms isolé

Vérifiez la classe de stockage disponible puis créez l'espace de noms `demo` :

```bash
kubectl get storageclasses
kubectl create ns demo
```

Résultat attendu :

```text
NAME                 PROVISIONER             RECLAIMPOLICY   VOLUMEBINDINGMODE      ALLOWVOLUMEEXPANSION   AGE
standard (default)   rancher.io/local-path   Delete          WaitForFirstConsumer   false                  6h22m
namespace/demo created
```

## Étape 2 : Lister les versions MariaDB disponibles

L'installation de KubeDB crée un objet `MariaDBVersion` pour chaque version
prise en charge. Listez les 15 versions du catalogue :

```bash
kubectl get mariadbversions
```

Résultat attendu :

```text
NAME      VERSION   DB_IMAGE                                        DEPRECATED   AGE
10.10.7   10.10.7   ghcr.io/appscode-images/mariadb:10.10.7-jammy                10d
10.11.6   10.11.6   ghcr.io/appscode-images/mariadb:10.11.6-jammy                10d
10.4.32   10.4.32   ghcr.io/appscode-images/mariadb:10.4.32-focal                10d
10.5.23   10.5.23   ghcr.io/appscode-images/mariadb:10.5.23-focal                10d
10.6.16   10.6.16   ghcr.io/appscode-images/mariadb:10.6.16-focal                10d
11.0.4    11.0.4    ghcr.io/appscode-images/mariadb:11.0.4-jammy                 10d
11.1.3    11.1.3    ghcr.io/appscode-images/mariadb:11.1.3-jammy                 10d
11.2.2    11.2.2    ghcr.io/appscode-images/mariadb:11.2.2-jammy                 10d
11.3.2    11.3.2    ghcr.io/appscode-images/mariadb:11.3.2-jammy                 10d
11.4.3    11.4.3    ghcr.io/appscode-images/mariadb:11.4.3-noble                 10d
11.5.2    11.5.2    ghcr.io/appscode-images/mariadb:11.5.2-noble                 10d
11.6.2    11.6.2    ghcr.io/appscode-images/mariadb:11.6.2-noble                 10d
11.8.5    11.8.5    ghcr.io/appscode-images/mariadb:11.8.5-noble                 10d
12.1.2    12.1.2    ghcr.io/appscode-images/mariadb:12.1.2-noble                 10d
12.3.2    12.3.2    ghcr.io/appscode-images/mariadb:12.3.2-noble                 2d1h
```

## Étape 3 : Déployer MariaDB 12.3.2 autonome

Enregistrez ce manifeste dans `sample-mariadb.yaml` puis appliquez-le :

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
  deletionPolicy: Delete
```

```bash
kubectl apply -f sample-mariadb.yaml
```

Résultat attendu :

```text
mariadb.kubedb.com/sample-mariadb created
```

**NOTE :** Sur un opérateur KubeDB `v2024.6.4` ou antérieur, utilisez
`apiVersion: kubedb.com/v1alpha2` et le champ `spec.terminationPolicy`.

**NOTE :** Ne définissez pas `resources.limits` dans `spec.storage`. La taille
du PVC provient uniquement de `resources.requests.storage`.

Surveillez le provisionnement et vérifiez les objets Kubernetes générés :

```bash
kubectl get mariadb -n demo sample-mariadb
kubectl get petset,pvc,svc -n demo
```

Résultat attendu :

```text
NAME             VERSION   STATUS   AGE
sample-mariadb   12.3.2    Ready    2m

NAME                             READY   AGE
petset.apps.k8s.appscode.com/sample-mariadb   1/1     2m

NAME                                          STATUS   CAPACITY   ACCESS MODES   STORAGECLASS   AGE
persistentvolumeclaim/data-sample-mariadb-0   Bound    1Gi        RWO            standard       2m

NAME                          TYPE        CLUSTER-IP       PORT(S)    AGE
service/sample-mariadb        ClusterIP   10.105.207.172   3306/TCP   2m
service/sample-mariadb-pods   ClusterIP   None             3306/TCP   2m
```

L'opérateur crée aussi le service directeur `kubedb` et l'objet `AppBinding`
associé. Vérifiez les conditions détaillées avec `kubectl describe` :

```bash
kubectl describe mariadb -n demo sample-mariadb
```

Confirmez que `Status.Phase` affiche `Ready` et que la condition
`AcceptingConnection` vaut `True`.

## Étape 4 : Se connecter et exécuter des opérations SQL

KubeDB crée le secret `sample-mariadb-auth` avec les clés `username` (`root`)
et `password`. Extrayez ces identifiants :

```bash
kubectl get secret -n demo sample-mariadb-auth \
  -o jsonpath='{.data.username}' | base64 -d
echo ""
kubectl get secret -n demo sample-mariadb-auth \
  -o jsonpath='{.data.password}' | base64 -d
echo ""
```

Ouvrez une session SQL interactive dans le pod `sample-mariadb-0` :

```bash
# Connect to MariaDB inside the sandbox pod using environment credentials
kubectl exec -it -n demo sample-mariadb-0 -- \
  bash -c 'mariadb -u root -p"${MYSQL_ROOT_PASSWORD}"'
```

Exécutez quelques requêtes de base dans le moniteur MariaDB :

```sql
SHOW DATABASES;
CREATE DATABASE sandbox;
USE sandbox;
CREATE TABLE items (id INT PRIMARY KEY, label VARCHAR(50));
INSERT INTO items VALUES (1, 'kubedb-12.3.2');
SELECT * FROM items;
QUIT;
```

Résultat attendu :

```text
+----+---------------+
| id | label         |
+----+---------------+
|  1 | kubedb-12.3.2 |
+----+---------------+
1 row in set (0.001 sec)
```

## Étape 5 : Observer l'arrêt temporaire et les politiques de suppression

KubeDB contrôle la suppression des ressources via `spec.deletionPolicy` :

- `DoNotTerminate` : bloque toute suppression via le webhook de validation.
- `Halt` : supprime le PetSet et les services, mais conserve PVC et secrets.
- `Delete` : valeur par défaut qui supprime PetSet, services et PVC, mais
  conserve les secrets et instantanés.
- `WipeOut` : supprime définitivement toutes les ressources associées.

Testez la mise en pause sans suppression des données via `spec.halted` :

```bash
kubectl patch mariadb -n demo sample-mariadb \
  --type merge -p '{"spec":{"halted":true}}'
kubectl get mariadb,pvc,secret -n demo
```

Résultat attendu :

```text
NAME             VERSION   STATUS   AGE
sample-mariadb   12.3.2    Halted   10m
```

Le PVC `data-sample-mariadb-0` et le secret `sample-mariadb-auth` restent
présents. Passez `spec.halted` à `false` pour redémarrer l'instance si besoin.

**NOTE :** Pour des tests rapides jetables, utilisez `storageType: Ephemeral`
(volume `emptyDir`) et `deletionPolicy: WipeOut`.

## Étape 6 : Nettoyer le bac à sable

Passez la politique sur `WipeOut` puis supprimez la base et l'espace de noms :

```bash
kubectl patch mariadb -n demo sample-mariadb \
  --type merge -p '{"spec":{"deletionPolicy":"WipeOut"}}'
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
| Poursuivre avec le cluster haute disponibilité | [Laboratoire Galera à 3 nœuds](02-deployer-cluster-galera-bac-a-sable.md) |
| Déployer Galera en production | [Déployer un cluster MariaDB Galera](../02-guides-pratiques/deploiement/deployer-cluster-galera.md) |
| Parcourir tous les guides opérationnels | [Guides pratiques](../02-guides-pratiques/index.md) |
| Consulter le catalogue des versions et CRD | [Matrice des CRD et catalogue MariaDBVersion](../03-reference/architecture-specs/matrice-crd-et-catalogue-versions.md) |
| Explorer toute la référence technique | [Référence technique](../03-reference/index.md) |
| Comprendre le contrôleur et son cycle de vie | [Cycle de vie de l'opérateur KubeDB MariaDB](../04-explications/vue-architecture/cycle-de-vie-kubedb-mariadb.md) |
| Découvrir les explications d'architecture | [Explications](../04-explications/index.md) |
