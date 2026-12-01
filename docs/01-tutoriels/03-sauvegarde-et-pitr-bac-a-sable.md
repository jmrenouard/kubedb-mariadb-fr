# Exécuter un laboratoire local de sauvegarde et de reprise PITR

**Objectif pédagogique :** Exécuter une sauvegarde logique avec KubeStash
puis configurer l'archivage continu et une reprise PITR sur MariaDB 12.3.2.

**AVERTISSEMENT :** Exécutez cette leçon uniquement dans un cluster Kubernetes
de bac à sable isolé. Ne lancez jamais ces commandes en production.

## Prérequis

Vérifiez la présence des éléments suivants dans votre cluster de test :

- Un cluster Kubernetes (`kind`, `minikube` ou cluster de laboratoire) avec
  `kubectl` configuré.
- Les opérateurs KubeDB v2026.11.15 et KubeStash installés, plus le plugin
  `kubectl` KubeStash.
- `external-snapshotter` et un pilote CSI compatible (comme Longhorn) pour la
  partie archivage continu et PITR.
- Un compartiment S3/MinIO ou GCS de test avec identifiants d'accès valides.

## Ce que vous allez construire

À la fin de ce laboratoire, vous aurez validé deux flux de protection :

1. Une sauvegarde logique chiffrée KubeStash suivie d'une restauration dans une
   nouvelle instance MariaDB `12.3.2`.
2. Un archivage continu des journaux binaires avec `MariaDBArchiver` suivi
   d'une reprise à un instant précis (`recoveryTimestamp`).

### Chronologie de sauvegarde logique et de reprise PITR

```mermaid
flowchart LR
    DB["MariaDB 12.3.2 (demo)"] --> KS["BackupConfiguration (mariadb-dump)"]
    KS --> S3["BackupStorage (S3 ou GCS)"]
    DB --> SK["Sidekick (journaux binlog)"]
    DB --> VS["VolumeSnapshotter (instantané CSI)"]
    SK --> S3
    VS --> S3
    S3 --> RS["RestoreSession (sauvegarde logique)"]
    S3 --> PITR["MariaDB init.archiver (recoveryTimestamp)"]
    RS --> R1["restored-mariadb (Ready)"]
    PITR --> R2["restore-mariadb (état avant erreur)"]
```

![Chronologie de sauvegarde logique et de reprise PITR diagram 1](../assets/diagrams/01-tutoriels-03-sauvegarde-et-pitr-bac-a-sable-d1.png)

## Étape 1 : Préparer l'espace de noms et le stockage de sauvegarde

Créez l'espace de noms isolé `demo` :

```bash
kubectl create ns demo
```

Créez le secret d'accès au compartiment S3 de test (`storage-secret.yaml`) et
le secret de chiffrement Restic (`encrypt-secret.yaml`) :

```yaml
apiVersion: v1
kind: Secret
type: Opaque
metadata:
  name: storage
  namespace: demo
stringData:
  AWS_ACCESS_KEY_ID: "<your-access-key>"
  AWS_SECRET_ACCESS_KEY: "<your-secret-key>"
  AWS_ENDPOINT: "https://ap-south-1.linodeobjects.com"
```

```yaml
apiVersion: v1
kind: Secret
type: Opaque
metadata:
  name: encrypt-secret
  namespace: demo
stringData:
  RESTIC_PASSWORD: "changeit"
```

Déclarez le backend `BackupStorage` (`backupstorage.yaml`) et la politique de
rétention `RetentionPolicy` (`retentionpolicy.yaml`) :

```yaml
apiVersion: storage.kubestash.com/v1alpha1
kind: BackupStorage
metadata:
  name: demo-s3-storage
  namespace: demo
spec:
  storage:
    provider: s3
    s3:
      bucket: test-archiver
      endpoint: https://ap-south-1.linodeobjects.com
      region: ap-south-1
      prefix: backup
      secretName: storage
  usagePolicy:
    allowedNamespaces:
      from: All
  default: true
  deletionPolicy: WipeOut
```

```yaml
apiVersion: storage.kubestash.com/v1alpha1
kind: RetentionPolicy
metadata:
  name: demo-retention
  namespace: demo
spec:
  default: true
  maxRetentionPeriod: "30d"
  successfulSnapshots:
    last: 5
  failedSnapshots:
    last: 2
  usagePolicy:
    allowedNamespaces:
      from: All
```

Appliquez ces quatre ressources :

```bash
kubectl apply -f storage-secret.yaml
kubectl apply -f encrypt-secret.yaml
kubectl apply -f backupstorage.yaml
kubectl apply -f retentionpolicy.yaml
```

**NOTE :** Dans `RetentionPolicy`, les champs `successfulSnapshots` et
`failedSnapshots` utilisent des objets imbriqués avec la clé `last`.

## Étape 2 : Exécuter une sauvegarde et une restauration logiques KubeStash

Déployez une base `sample-mariadb` version `12.3.2` (`sample-mariadb.yaml`) :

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
    accessModes:
      - ReadWriteOnce
    resources:
      requests:
        storage: 1Gi
  deletionPolicy: WipeOut
```

```bash
kubectl apply -f sample-mariadb.yaml
kubectl wait -n demo mariadb/sample-mariadb \
  --for=jsonpath='{.status.phase}'=Ready --timeout=10m
kubectl get appbindings -n demo sample-mariadb
```

Insérez 10 lignes de test dans `hello.demo_table` :

```bash
kubectl exec -it -n demo sample-mariadb-0 -- bash -c '
mariadb -uroot -p"${MYSQL_ROOT_PASSWORD}" <<SQL
CREATE DATABASE hello;
USE hello;
CREATE TABLE demo_table (
  id BIGINT(20) NOT NULL,
  name VARCHAR(255) DEFAULT NULL,
  PRIMARY KEY (id)
);
INSERT INTO demo_table (id, name) VALUES
  (1, "John"), (2, "Jane"), (3, "Bob"), (4, "Alice"), (5, "Charlie"),
  (6, "Diana"), (7, "Eve"), (8, "Frank"), (9, "Grace"), (10, "Henry");
SELECT COUNT(*) FROM demo_table;
SQL'
```

Créez la ressource `BackupConfiguration` (`backupconfiguration.yaml`) :

```yaml
apiVersion: core.kubestash.com/v1alpha1
kind: BackupConfiguration
metadata:
  name: sample-mariadb-backup
  namespace: demo
spec:
  target:
    apiGroup: kubedb.com
    kind: MariaDB
    namespace: demo
    name: sample-mariadb
  backends:
    - name: s3-backend
      storageRef:
        namespace: demo
        name: demo-s3-storage
      retentionPolicy:
        name: demo-retention
        namespace: demo
  sessions:
    - name: frequent-backup
      scheduler:
        schedule: "*/5 * * * *"
        jobTemplate:
          backoffLimit: 1
      repositories:
        - name: s3-mariadb-repo
          backend: s3-backend
          directory: /mariadb
          encryptionSecret:
            name: encrypt-secret
            namespace: demo
      addon:
        name: mariadb-addon
        tasks:
          - name: logical-backup
```

Appliquez le manifeste puis vérifiez le dépôt et la session de sauvegarde :

```bash
kubectl apply -f backupconfiguration.yaml
kubectl get backupconfiguration,repository,backupsession -n demo
kubectl get snapshot.storage.kubestash.com -n demo \
  -l kubestash.com/repo-name=s3-mariadb-repo
```

Résultat attendu :

```text
NAME                    PHASE   PAUSED   AGE
sample-mariadb-backup   Ready            2m

NAME              INTEGRITY   SNAPSHOT-COUNT   PHASE   AGE
s3-mariadb-repo   true        1                Ready   2m
```

Créez la cible `restored-mariadb` en attente de restauration initiale puis
lancez `RestoreSession` :

```yaml
apiVersion: kubedb.com/v1
kind: MariaDB
metadata:
  name: restored-mariadb
  namespace: demo
spec:
  init:
    waitForInitialRestore: true
  version: "12.3.2"
  replicas: 3
  topology:
    mode: GaleraCluster
  storageType: Durable
  storage:
    accessModes:
      - ReadWriteOnce
    resources:
      requests:
        storage: 1Gi
  deletionPolicy: WipeOut
```

```yaml
apiVersion: core.kubestash.com/v1alpha1
kind: RestoreSession
metadata:
  name: sample-mariadb-restore
  namespace: demo
spec:
  target:
    apiGroup: kubedb.com
    kind: MariaDB
    namespace: demo
    name: restored-mariadb
  dataSource:
    repository: s3-mariadb-repo
    snapshot: latest
    encryptionSecret:
      name: encrypt-secret
      namespace: demo
  addon:
    name: mariadb-addon
    tasks:
      - name: logical-backup-restore
```

Appliquez les deux manifestes et vérifiez les 10 lignes restaurées :

```bash
kubectl apply -f restored-mariadb.yaml
kubectl apply -f restoresession.yaml
kubectl wait -n demo mariadb/restored-mariadb \
  --for=jsonpath='{.status.phase}'=Ready --timeout=10m
kubectl exec -it -n demo restored-mariadb-0 -- \
  bash -c 'mariadb -uroot -p"${MYSQL_ROOT_PASSWORD}" -e "SELECT COUNT(*) FROM hello.demo_table;"'
```

Résultat attendu :

```text
+----------+
| COUNT(*) |
+----------+
|       10 |
+----------+
```

## Étape 3 : Configurer l'archivage continu avec MariaDBArchiver

Vérifiez qu'une `VolumeSnapshotClass` CSI (ici `longhorn-snapshot-vsc`) existe
dans votre cluster :

```bash
kubectl get volumesnapshotclasses
```

Créez la ressource `MariaDBArchiver` (`mariadbarchiver.yaml`) :

```yaml
apiVersion: archiver.kubedb.com/v1alpha1
kind: MariaDBArchiver
metadata:
  name: mariadbarchiver-sample
  namespace: demo
spec:
  pause: false
  databases:
    namespaces:
      from: Selector
      selector:
        matchLabels:
          kubernetes.io/metadata.name: demo
    selector:
      matchLabels:
        archiver: "true"
  retentionPolicy:
    name: demo-retention
    namespace: demo
  encryptionSecret:
    name: "encrypt-secret"
    namespace: "demo"
  fullBackup:
    driver: "VolumeSnapshotter"
    task:
      params:
        volumeSnapshotClassName: "longhorn-snapshot-vsc"
    scheduler:
      successfulJobsHistoryLimit: 1
      failedJobsHistoryLimit: 1
      schedule: "*/30 * * * *"
    sessionHistoryLimit: 2
  manifestBackup:
    scheduler:
      successfulJobsHistoryLimit: 1
      failedJobsHistoryLimit: 1
      schedule: "*/30 * * * *"
    sessionHistoryLimit: 2
  backupStorage:
    ref:
      name: "demo-s3-storage"
      namespace: "demo"
```

Déployez une instance MariaDB `12.3.2` reliée à `mariadbarchiver-sample` avec
les options binlog requises (`pitr-mariadb.yaml`) :

```yaml
apiVersion: kubedb.com/v1
kind: MariaDB
metadata:
  name: mariadb
  namespace: demo
  labels:
    archiver: "true"
spec:
  version: "12.3.2"
  replicas: 3
  topology:
    mode: GaleraCluster
  storageType: Durable
  storage:
    storageClassName: "longhorn"
    accessModes:
      - ReadWriteOnce
    resources:
      requests:
        storage: 10Gi
  archiver:
    ref:
      name: mariadbarchiver-sample
      namespace: demo
  deletionPolicy: WipeOut
  podTemplate:
    spec:
      containers:
        - name: mariadb
          args:
            - "--log-bin"
            - "--log-slave-updates"
            - "--wsrep-gtid-mode=ON"
```

Appliquez les deux ressources et contrôlez le pod `mariadb-sidekick` ainsi que
le `VolumeSnapshot` initial :

```bash
kubectl apply -f mariadbarchiver.yaml
kubectl apply -f pitr-mariadb.yaml
kubectl wait -n demo mariadb/mariadb \
  --for=jsonpath='{.status.phase}'=Ready --timeout=10m
kubectl get pod,backupsession,volumesnapshots -n demo
```

## Étape 4 : Simuler une suppression accidentelle et restaurer en PITR

Insérez 10 lignes dans `hello.demo_table` sur `mariadb-0`, relevez l'horodatage
UTC via `SELECT NOW();`, puis simulez une erreur avec `DROP TABLE` :

```bash
# Seed test rows and capture the UTC recovery timestamp
kubectl exec -it -n demo mariadb-0 -- bash -c '
mariadb -uroot -p"${MYSQL_ROOT_PASSWORD}" <<SQL
CREATE DATABASE hello;
USE hello;
CREATE TABLE demo_table (id BIGINT(20) NOT NULL PRIMARY KEY, name VARCHAR(255));
INSERT INTO demo_table VALUES
  (1,"John"),(2,"Jane"),(3,"Bob"),(4,"Alice"),(5,"Charlie"),
  (6,"Diana"),(7,"Eve"),(8,"Frank"),(9,"Grace"),(10,"Henry");
SELECT NOW();
SQL'

# Simulate accidental table drop and force a binlog flush
kubectl exec -it -n demo mariadb-0 -- bash -c '
mariadb -uroot -p"${MYSQL_ROOT_PASSWORD}" -e "DROP TABLE hello.demo_table; FLUSH LOGS;"'
```

Créez `restore-mariadb.yaml` en remplaçant `recoveryTimestamp` par l'horodatage
UTC relevé avant le `DROP TABLE` :

```yaml
apiVersion: kubedb.com/v1
kind: MariaDB
metadata:
  name: restore-mariadb
  namespace: demo
spec:
  init:
    archiver:
      encryptionSecret:
        name: encrypt-secret
        namespace: demo
      fullDBRepository:
        name: mariadb-full
        namespace: demo
      recoveryTimestamp: "2024-09-17T05:28:26Z"
  version: "12.3.2"
  replicas: 3
  topology:
    mode: GaleraCluster
  storageType: Durable
  storage:
    storageClassName: "longhorn"
    accessModes:
      - ReadWriteOnce
    resources:
      requests:
        storage: 10Gi
  deletionPolicy: WipeOut
  podTemplate:
    spec:
      containers:
        - name: mariadb
          args:
            - "--log-bin"
            - "--log-slave-updates"
            - "--wsrep-gtid-mode=ON"
```

Appliquez le manifeste puis vérifiez la présence des 10 lignes récupérées :

```bash
kubectl apply -f restore-mariadb.yaml
kubectl wait -n demo mariadb/restore-mariadb \
  --for=jsonpath='{.status.phase}'=Ready --timeout=10m
kubectl exec -it -n demo restore-mariadb-0 -- \
  bash -c 'mariadb -uroot -p"${MYSQL_ROOT_PASSWORD}" -e "SELECT COUNT(*) FROM hello.demo_table;"'
```

Résultat attendu :

```text
+----------+
| COUNT(*) |
+----------+
|       10 |
+----------+
```

## Étape 5 : Nettoyer le bac à sable

Supprimez toutes les ressources de sauvegarde, les bases et l'espace de noms :

```bash
kubectl delete backupconfiguration,restoresession,mariadbarchiver --all -n demo
kubectl delete mariadb --all -n demo
kubectl delete backupstorage,retentionpolicy --all -n demo
kubectl delete secret -n demo storage encrypt-secret
kubectl delete ns demo
```

## Prochaines étapes

| Objectif | Page |
| :--- | :--- |
| Poursuivre avec la supervision Prometheus et Grafana | [Superviser MariaDB avec Prometheus et Grafana](04-superviser-mariadb-prometheus-grafana.md) |
| Appliquer les procédures KubeStash en production | [Sauvegarder et restaurer MariaDB avec KubeStash](../02-guides-pratiques/exploitation/sauvegarder-et-restaurer-kubestash.md) |
| Déployer le PITR sur S3 ou NFS | [Configurer l'archivage continu et le PITR](../02-guides-pratiques/exploitation/configurer-pitr-s3-et-nfs.md) |
| Consulter tous les guides opérationnels | [Guides pratiques](../02-guides-pratiques/index.md) |
| Vérifier tous les champs de sauvegarde et PITR | [Référence sauvegarde, restauration et PITR](../03-reference/configuration/specification-sauvegarde-et-pitr.md) |
| Parcourir la référence complète | [Référence technique](../03-reference/index.md) |
| Étudier l'architecture de sauvegarde et PITR | [Architecture sauvegarde, PITR et branchement](../04-explications/vue-architecture/architecture-sauvegarde-pitr-branching.md) |
| Explorer les autres explications | [Explications](../04-explications/index.md) |
