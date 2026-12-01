# Tutoriel 6 : Démarrage rapide MySQL 9.7.1 autonome avec KubeDB

**Objectif pédagogique :** Déployer une base MySQL `9.7.1` autonome avec
KubeDB, l'inspecter via `kubectl dba`, tester des requêtes SQL et nettoyer le
bac à sable.

**AVERTISSEMENT :** Exécutez cette leçon uniquement dans un cluster Kubernetes
local isolé. Ne lancez jamais ces commandes en production.

![Cycle de vie MySQL KubeDB](../assets/architecture/mysql-lifecycle.png)

## Prérequis

Vérifiez la disponibilité des composants suivants sur votre poste :

- Un cluster Kubernetes local (`kind` ou `minikube`) et `kubectl` configuré.
- L'opérateur KubeDB `v2026.11.15` (avec `MySQL` activé) et le plugin
  `kubectl dba` (`v0.69.0`) installés.
- Une classe de stockage (`StorageClass`) active dans le cluster.
- Un client local `mysql` (optionnel pour le test via `port-forward`).

## Ce que vous allez construire

Au terme de ce tutoriel, vous aurez réalisé quatre étapes clés :

1. Consulté les 15 entrées du catalogue `MySQLVersion` jusqu'à `9.7.1`.
2. Déployé une instance `MySQL` `9.7.1` autonome dans l'espace de noms `demo`.
3. Inspecté l'instance avec `kubectl dba describe`, puis exécuté des requêtes
   SQL via `kubectl dba connect mysql` et un client MySQL standard.
4. Testé l'arrêt temporaire, les politiques de suppression et nettoyé le bac à
   sable.

### Flux de réconciliation MySQL en bac à sable

```mermaid
flowchart LR
    CR["Objet MySQL 9.7.1 (namespace demo)"] --> PROV["Provisioner KubeDB"]
    PROV --> WORK["PetSet + PVC + Secret auth"]
    PROV --> NET["Service (3306) + AppBinding"]
    NET --> CONN["Connexion kubectl dba connect mysql"]
```

![Flux de réconciliation MySQL en bac à sable diagram 1](../assets/diagrams/01-tutoriels-06-demarrage-rapide-mysql-autonome-d1.png)

## Étape 1 : Préparer l'espace de noms et lister le catalogue MySQLVersion

Vérifiez la `StorageClass` disponible puis créez l'espace de noms isolé
`demo` :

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

L'installation de KubeDB enregistre un objet `MySQLVersion` pour chaque
version MySQL prise en charge. Listez les 15 entrées du catalogue :

```bash
kubectl get mysqlversions
```

Résultat attendu :

```text
NAME            VERSION   DISTRIBUTION   DB_IMAGE                                      DEPRECATED   AGE
5.7.42-debian   5.7.42    Official       ghcr.io/appscode-images/mysql:5.7.42-debian                10d
5.7.44          5.7.44    Official       ghcr.io/appscode-images/mysql:5.7.44-oracle                10d
8.0.31-innodb   8.0.31    MySQL          ghcr.io/appscode-images/mysql:8.0.31-oracle                10d
8.0.35          8.0.35    Official       ghcr.io/appscode-images/mysql:8.0.35-oracle                10d
8.0.36          8.0.36    Official       ghcr.io/appscode-images/mysql:8.0.36-debian                10d
8.1.0           8.1.0     Official       ghcr.io/appscode-images/mysql:8.1.0-oracle                 10d
8.2.0           8.2.0     Official       ghcr.io/appscode-images/mysql:8.2.0-oracle                 10d
8.4.2           8.4.2     Official       ghcr.io/appscode-images/mysql:8.4.2-oracle                 10d
8.4.3           8.4.3     Official       ghcr.io/appscode-images/mysql:8.4.3-oracle                 10d
8.4.8           8.4.8     Official       ghcr.io/appscode-images/mysql:8.4.8-oracle                 10d
9.0.1           9.0.1     Official       ghcr.io/appscode-images/mysql:9.0.1-oracle                 10d
9.1.0           9.1.0     Official       ghcr.io/appscode-images/mysql:9.1.0-oracle                 10d
9.4.0           9.4.0     Official       ghcr.io/appscode-images/mysql:9.4.0-oracle                 10d
9.6.0           9.6.0     Official       ghcr.io/appscode-images/mysql:9.6.0-oracle                 10d
9.7.1           9.7.1     Official       ghcr.io/appscode-images/mysql:9.7.1-oracle                 2d1h
```

## Étape 2 : Déployer MySQL 9.7.1 autonome

Enregistrez ce manifeste dans `mysql-quickstart.yaml` puis appliquez-le dans
l'espace de noms `demo` :

```yaml
apiVersion: kubedb.com/v1
kind: MySQL
metadata:
  name: mysql-quickstart
  namespace: demo
spec:
  version: "9.7.1"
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
kubectl apply -f mysql-quickstart.yaml
```

Résultat attendu :

```text
mysql.kubedb.com/mysql-quickstart created
```

**NOTE :** Sur un opérateur KubeDB `v2024.6.4` ou antérieur, utilisez
`apiVersion: kubedb.com/v1alpha2` et le champ `spec.terminationPolicy`.

**NOTE :** Ne définissez pas `resources.limits` dans `spec.storage`. KubeDB
dimensionne le PVC uniquement à partir de `resources.requests.storage`.

## Étape 3 : Inspecter la base avec kubectl dba describe

KubeDB reconnaît le nom court `my` pour la ressource `MySQL`. Vérifiez l'état
de provisionnement et les ressources créées par l'opérateur :

```bash
kubectl get my -n demo mysql-quickstart
kubectl get petset,pvc,svc,appbinding -n demo
```

Résultat attendu :

```text
NAME               VERSION   STATUS   AGE
mysql-quickstart   9.7.1     Ready    2m

NAME                                            READY   AGE
petset.apps.k8s.appscode.com/mysql-quickstart   1/1     2m

NAME                                            STATUS   CAPACITY   ACCESS MODES   STORAGECLASS   AGE
persistentvolumeclaim/data-mysql-quickstart-0   Bound    1Gi        RWO            standard       2m

NAME                            TYPE        CLUSTER-IP      PORT(S)    AGE
service/mysql-quickstart        ClusterIP   10.96.150.194   3306/TCP   2m
service/mysql-quickstart-pods   ClusterIP   None            3306/TCP   2m

NAME                                                TYPE               VERSION   AGE
appbinding.appcatalog.appscode.com/mysql-quickstart kubedb.com/mysql   9.7.1     2m
```

Inspectez maintenant l'ensemble des composants (`PetSet`, `Service`, secret
`mysql-quickstart-auth`, `AppBinding` et événements) en une seule commande :

```bash
kubectl dba describe my -n demo mysql-quickstart
```

Résultat attendu (extrait) :

```text
Name:               mysql-quickstart
Namespace:          demo
Replicas:           1  total
Status:             Ready
StorageType:        Durable
Volume:
  StorageClass:     standard
  Capacity:         1Gi
  Access Modes:     RWO
Auth Secret:
  Name:             mysql-quickstart-auth
  Type:             kubernetes.io/basic-auth
AppBinding:
  Name:             mysql-quickstart
  Spec:
    Client Config:
      URL:          tcp(mysql-quickstart.demo.svc:3306)/
    Type:           kubedb.com/mysql
    Version:        9.7.1
```

**NOTE :** Une fois le `PetSet` créé, les champs `spec.authSecret`,
`spec.init`, `spec.storageType`, `spec.storage` et
`spec.podTemplate.spec.nodeSelector` n'acceptent plus de modification directe
via `kubectl edit`.

## Étape 4 : Se connecter et vérifier les opérations SQL

### Méthode 1 : Connexion directe via `kubectl dba connect mysql`

Ouvrez une session interactive sur le pod primaire avec le plugin CLI :

```bash
kubectl dba connect mysql -n demo mysql-quickstart
```

Exécutez une création de base, une insertion et une lecture de contrôle dans
le moniteur MySQL :

```sql
SHOW DATABASES;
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
QUIT;
```

Résultat attendu :

```text
+----+-------+-------+-------+
| id | type  | quant | color |
+----+-------+-------+-------+
|  1 | slide |     2 | blue  |
+----+-------+-------+-------+
1 row in set (0.00 sec)
```

### Méthode 2 : Connexion via AppBinding, secret d'authentification et client SQL

KubeDB crée le secret `mysql-quickstart-auth` avec les clés `username`
(`root`) et `password`, ainsi que l'objet `AppBinding` exposant l'URL interne.
Extrayez ces informations :

```bash
# Read the AppBinding endpoint URL and decode credentials from the auth Secret
kubectl get appbinding -n demo mysql-quickstart \
  -o jsonpath='{.spec.clientConfig.url}{"\n"}'
kubectl get secret -n demo mysql-quickstart-auth \
  -o jsonpath='{.data.username}' | base64 -d
echo ""
kubectl get secret -n demo mysql-quickstart-auth \
  -o jsonpath='{.data.password}' | base64 -d
echo ""
```

Redirigez le port `3306` du service `mysql-quickstart` dans un terminal, puis
interrogez la base avec votre client `mysql` local (ou via `kubectl exec`) :

```bash
# Forward the primary MySQL service port to localhost
kubectl port-forward svc/mysql-quickstart -n demo 3306:3306
```

Dans un second terminal, vérifiez la lecture de la table `playground.equipment`
avec le mot de passe extrait :

```bash
# Query the table through the forwarded service using the standard mysql client
mysql --host=127.0.0.1 --port=3306 -u root -p \
  -e "SELECT * FROM playground.equipment;"
```

**NOTE :** Sur un cluster MySQL répliqué (Group Replication ou InnoDB Cluster),
KubeDB ajoute un second service `<nom>-standby` en lecture seule pour les pods
portant l'étiquette `mysql.kubedb.com/role=secondary`.

## Étape 5 : Observer l'arrêt temporaire et les politiques de suppression

Le champ `spec.deletionPolicy` régit la suppression des ressources liées :

- `DoNotTerminate` : bloque toute suppression via le webhook de validation.
- `Halt` : supprime le `PetSet` et les services, mais conserve PVC, secrets et
  instantanés.
- `Delete` : valeur par défaut qui supprime `PetSet`, services et PVC, mais
  conserve les secrets et instantanés.
- `WipeOut` : supprime définitivement toutes les ressources associées.

Testez la mise en pause sans perte de données via `spec.halted: true` :

```bash
kubectl patch my -n demo mysql-quickstart \
  --type merge -p '{"spec":{"halted":true}}'
kubectl get my,petset,pvc,secret -n demo
```

Résultat attendu :

```text
NAME                                VERSION   STATUS   AGE
mysql.kubedb.com/mysql-quickstart   9.7.1     Halted   12m
```

Le PVC `data-mysql-quickstart-0` et le secret `mysql-quickstart-auth` restent
intacts. Remettez `spec.halted` à `false` pour redémarrer l'instance.

**NOTE :** Pour des tests jetables rapides, utilisez `storageType: Ephemeral`
(volume `emptyDir`) et `deletionPolicy: WipeOut`.

## Étape 6 : Nettoyer le bac à sable

Passez la politique de suppression à `WipeOut`, supprimez l'objet `MySQL` puis
supprimez l'espace de noms `demo` :

```bash
kubectl patch my -n demo mysql-quickstart \
  --type merge -p '{"spec":{"deletionPolicy":"WipeOut"}}'
kubectl delete my -n demo mysql-quickstart
kubectl delete ns demo
```

Résultat attendu :

```text
mysql.kubedb.com "mysql-quickstart" deleted
namespace "demo" deleted
```

## Prochaines étapes

| Objectif | Page |
| :--- | :--- |
| Revoir l'installation du bac à sable opérateur | [Tutoriel 0 : Installer l'opérateur KubeDB](00-installer-operateur-kubedb-bac-a-sable.md) |
| Comparer avec le démarrage rapide MariaDB | [Tutoriel 1 : Démarrage rapide MariaDB](01-demarrage-rapide-mariadb-autonome.md) |
| Consulter les CRD MySQL et MySQLDatabase | [Spécifications des CRD MySQL](../03-reference/configuration/specification-operateur-mysql-et-schema.md) |
| Explorer toutes les commandes `kubectl dba` | [Référence CLI opérateur et kubectl-dba](../03-reference/cli-et-scripts/reference-operateur-webhook-et-kubectl-dba.md) |
| Comparer l'architecture MySQL et MariaDB | [Cycle de vie MySQL et parité MariaDB](../04-explications/vue-architecture/cycle-de-vie-operateur-mysql-et-parite-mariadb.md) |
