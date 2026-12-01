# Réinitialiser le mot de passe root d'une branche et exécuter les post-actions PII

Cette procédure isole le mot de passe `root` d'une ressource `Branch` MariaDB
`12.3.2` avec `spec.resetRootPassword: true`.
Elle anonymise ensuite les données PII avec `spec.postActions[]`.

## Prérequis

- Installez KubeDB `v2026.11.15`, KubeDB Ops-Manager (`RotateAuth`) et KubeDB
  Courier avec le CRD `Branch`.
- Disposez d'une `StorageClass` Ceph RBD (`ceph-rbd`) et d'une
  `VolumeSnapshotClass` compatible avec le clonage copy-on-write.
- Vérifiez la disponibilité de MariaDB `12.3.2` dans `MariaDBVersion`.
- Disposez des droits pour créer des `MariaDB`, des `Branch`, lire les secrets
  et examiner les Jobs dans `demo` et `dev`.
- Autorisez le trafic TCP sur le port `3306` entre les espaces de noms `demo`
  et `dev`.

## Consignes de sécurité

**ATTENTION :** Attendez la phase `Ready` de la ressource `Branch` avant de
donner l'accès aux utilisateurs ou aux applications.
Le service MariaDB cible peut répondre pendant la phase `ActionsRunning` avant
la fin de l'anonymisation PII.

**ATTENTION :** Écrivez chaque SQL de `postActions` de façon idempotente.
Un rafraîchissement planifié exécute de nouveau toute la liste des actions sur
chaque génération.

**ATTENTION :** N'écrivez aucun mot de passe en clair dans les images, les
arguments SQL ou les journaux.
Les secrets exposés compromettent l'accès à la base.

## Étapes

### Préparer les espaces de noms et la source Galera

1. Créez les espaces de noms `demo` et `dev` :

    ```bash
    kubectl create namespace demo
    kubectl create namespace dev
    ```

2. Enregistrez la source Galera `12.3.2` dans `mariadb-reset-source.yaml` :

    ```yaml
    apiVersion: kubedb.com/v1
    kind: MariaDB
    metadata:
      name: mariadb-reset-source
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

3. Appliquez le manifeste et attendez la phase `Ready` :

    ```bash
    kubectl apply -f mariadb-reset-source.yaml
    kubectl -n demo wait mariadb/mariadb-reset-source \
      --for=jsonpath='{.status.phase}'=Ready --timeout=15m
    ```

4. Relevez le Secret et le mot de passe `root` de la source :

    ```bash
    kubectl -n demo get mariadb mariadb-reset-source \
      -o jsonpath='{.spec.authSecret.name}{"\n"}'
    kubectl -n demo get secret mariadb-reset-source-auth \
      -o jsonpath='{.data.password}' | base64 -d
    ```

5. Alimentez la base source `branchdb` avec les tables `customers` et
   `sensitive_tokens` :

    ```bash
    kubectl -n demo exec -it mariadb-reset-source-0 -c mariadb -- \
      mariadb -u root -p
    ```

    ```sql
    CREATE DATABASE branchdb;
    USE branchdb;

    CREATE TABLE customers (
      id integer PRIMARY KEY,
      full_name varchar(100) NOT NULL,
      email varchar(255) NOT NULL,
      phone varchar(30) NOT NULL
    );
    INSERT INTO customers (id, full_name, email, phone) VALUES
      (1, 'Customer 1', 'customer1@example.com', '+1-555-0001'),
      (2, 'Customer 2', 'customer2@example.com', '+1-555-0002'),
      (3, 'Customer 3', 'customer3@example.com', '+1-555-0003'),
      (4, 'Customer 4', 'customer4@example.com', '+1-555-0004'),
      (5, 'Customer 5', 'customer5@example.com', '+1-555-0005');

    CREATE TABLE sensitive_tokens (
      id integer PRIMARY KEY,
      token varchar(255) NOT NULL
    );
    INSERT INTO sensitive_tokens (id, token) VALUES
      (1, 'sample-token-1'),
      (2, 'sample-token-2');
    ```

### Créer une branche avec réinitialisation du mot de passe root

1. Enregistrez `branch-reset-root-password.yaml` avec
   `spec.resetRootPassword: true` :

    ```yaml
    apiVersion: courier.kubedb.com/v1alpha1
    kind: Branch
    metadata:
      name: mariadb-reset-branch
      namespace: demo
    spec:
      source:
        databaseRef:
          apiGroup: kubedb.com
          kind: MariaDB
          name: mariadb-reset-source
        namespace: demo
      target:
        namespace: dev
        name: mariadb-reset-branch
        storageClassName: ceph-rbd
        resources:
          requests:
            cpu: 500m
            memory: 1Gi
      resetRootPassword: true
      deletionPolicy: Delete
    ```

2. Appliquez le manifeste et attendez la phase `Ready` :

    ```bash
    kubectl apply -f branch-reset-root-password.yaml
    kubectl -n demo wait branch/mariadb-reset-branch \
      --for=jsonpath='{.status.phase}'=Ready --timeout=20m
    kubectl -n demo get branch mariadb-reset-branch
    ```

### Créer une branche avec post-actions d'anonymisation PII

1. Enregistrez `branch-post-actions.yaml` avec `spec.postActions[]` (combinable
   avec `resetRootPassword: true`) :

    ```yaml
    apiVersion: courier.kubedb.com/v1alpha1
    kind: Branch
    metadata:
      name: mariadb-pa-branch
      namespace: demo
    spec:
      source:
        databaseRef:
          apiGroup: kubedb.com
          kind: MariaDB
          name: mariadb-reset-source
        namespace: demo
      target:
        namespace: dev
        name: mariadb-pa-branch
        storageClassName: ceph-rbd
        resources:
          requests:
            cpu: 500m
            memory: 1Gi
      resetRootPassword: true
      postActions:
        - image: ghcr.io/appscode-images/mariadb:12.3.2-noble
          jobDefaults:
            imagePullPolicy: IfNotPresent
            backoffLimit: 3
            activeDeadlineSeconds: 900
            ttlSecondsAfterFinished: 3600
          jobTemplate:
            metadata:
              labels:
                branch-action: mariadb-pa-anonymize
            spec:
              # First statement: anonymize customer PII.
              # Second statement: drop sensitive_tokens after update succeeds.
              args:
                - mariadb
                - --protocol=TCP
                - --user=$(MYSQL_USER)
                - --database=branchdb
                - --verbose
                - --execute
                - "UPDATE customers SET full_name = 'Masked Customer', email = CONCAT('user', id, '@example.invalid'), phone = '+1-555-0000'; DROP TABLE IF EXISTS sensitive_tokens;"
              resources:
                requests:
                  cpu: 100m
                  memory: 128Mi
      deletionPolicy: Delete
    ```

2. Appliquez `branch-post-actions.yaml` et attendez la condition `Ready` :

    ```bash
    kubectl apply -f branch-post-actions.yaml
    kubectl -n demo wait branch/mariadb-pa-branch \
      --for=condition=Ready --timeout=20m
    kubectl -n demo get branch mariadb-pa-branch
    ```

**NOTE :** Courier exécute les `postActions` dans l'ordre de la liste après la
rotation du mot de passe.
Pendant l'exécution, la ressource `Branch` reste en phase `ActionsRunning`.

| Variable injectée | Source ou valeur | Rôle dans le conteneur `actions` |
| :--- | :--- | :--- |
| `MYSQL_HOST` | Nom du service cible (`mariadb-pa-branch`) | Connexion au service dans l'espace de noms cible |
| `MYSQL_TCP_PORT` | `3306` | Port TCP MariaDB |
| `MYSQL_USER` | Clé `username` du Secret cible | Passée par `--user=$(MYSQL_USER)` |
| `MYSQL_PWD` | Clé `password` du Secret cible | Fournit le mot de passe courant de la branche |

**NOTE :** Lors d'un rafraîchissement planifié, Courier crée un nouveau Job par
génération (`-gen1`, `-gen2`).
En mode multi-cluster, les Jobs s'exécutent dans l'espace de noms cible du
cluster cible.

## Vérification

### Vérifier l'isolation du mot de passe root

1. Vérifiez les conditions `Branch` et le `MariaDBOpsRequest` de rotation :

    ```bash
    kubectl -n demo get branch mariadb-reset-branch \
      -o jsonpath='{range .status.conditions[*]}{.type}{"\t"}{.status}{"\n"}{end}'
    kubectl -n dev get mariadbopsrequest mariadb-reset-branch-branch-reset-0 \
      -o custom-columns='NAME:.metadata.name,TYPE:.spec.type,DATABASE:.spec.databaseRef.name,PHASE:.status.phase'
    ```

2. Confirmez `RootPasswordReset: True`, `Ready: True` et la phase `Successful`
   de `RotateAuth`.

3. Comparez les mots de passe décodés des secrets source et cible :

    ```bash
    kubectl -n demo get secret mariadb-reset-source-auth \
      -o jsonpath='{.data.password}' | base64 -d
    kubectl -n dev get secret mariadb-reset-branch-auth \
      -o jsonpath='{.data.password}' | base64 -d
    ```

4. Depuis le pod source `mariadb-reset-source-0`, testez l'authentification TCP
   sur les deux services :

    ```bash
    kubectl -n demo exec -it mariadb-reset-source-0 -c mariadb -- bash
    # 1. Connect to branch with branch password (must succeed)
    mariadb --protocol=TCP -h mariadb-reset-branch.dev.svc -P 3306 \
      -u root -p branchdb -e "SELECT * FROM customers ORDER BY id;"
    # 2. Connect to branch with source password (must fail with ERROR 1045)
    mariadb --protocol=TCP -h mariadb-reset-branch.dev.svc -P 3306 \
      -u root -p branchdb
    # 3. Connect to source with source password (must succeed)
    mariadb --protocol=TCP -h mariadb-reset-source.demo.svc -P 3306 \
      -u root -p branchdb -e "SELECT * FROM customers ORDER BY id;"
    ```

### Vérifier les Jobs de post-actions et l'anonymisation PII

1. Listez les Jobs, les journaux `actions` et les conditions de
   `mariadb-pa-branch` :

    ```bash
    kubectl -n dev get jobs \
      -l courier.kubedb.com/branch=mariadb-pa-branch,courier.kubedb.com/branch-namespace=demo
    kubectl -n dev logs job/mariadb-pa-branch-post-action -c actions
    kubectl -n dev get pods -l branch-action=mariadb-pa-anonymize
    kubectl -n demo get branch mariadb-pa-branch \
      -o jsonpath='{range .status.conditions[*]}{.type}{"\t"}{.status}{"\n"}{end}'
    kubectl -n demo get branch mariadb-pa-branch \
      -o jsonpath='{.status.resources}{"\n"}'
    ```

2. Confirmez `PostActionsCompleted: True` et `Ready: True`.

3. Connectez-vous à `mariadb-pa-branch-0` avec le mot de passe cible et
   vérifiez l'anonymisation et la suppression de `sensitive_tokens` :

    ```bash
    kubectl -n dev exec -it mariadb-pa-branch-0 -c mariadb -- \
      mariadb -u root -p branchdb -e \
      "SELECT * FROM customers ORDER BY id;
       SELECT COUNT(*) = 0 AS sensitive_table_removed
       FROM information_schema.tables
       WHERE table_schema = 'branchdb' AND table_name = 'sensitive_tokens';"
    ```

4. Confirmez que les cinq lignes affichent `Masked Customer`,
   `user<id>@example.invalid`, `+1-555-0000` et `sensitive_table_removed = 1`.

5. Reconnectez-vous à `mariadb-reset-source-0` et confirmez que `customers` et
   `sensitive_tokens` gardent leurs valeurs d'origine.

## Retour arrière

1. Si un Job `postActions` échoue, la ressource `Branch` ne passe pas à `Ready`.
   Examinez les journaux du conteneur `actions`, corrigez le SQL et recréez la
   `Branch`.

2. Supprimez les branches avec `deletionPolicy: Delete` pour retirer les bases
   cibles, les PVC clonés, les secrets et les Jobs :

    ```bash
    kubectl -n demo delete branch mariadb-reset-branch --wait=true --timeout=15m
    kubectl -n demo delete branch mariadb-pa-branch --wait=true --timeout=15m
    ```

3. Supprimez la source de test si elle n'est plus utilisée :

    ```bash
    kubectl -n demo delete mariadb mariadb-reset-source --wait=true --timeout=15m
    ```

## Sections associées

- [Créer, personnaliser et rafraîchir des branches](../exploitation/creer-et-rafraichir-branches-mariadb.md)
- [Spécification CRD Branch](../../03-reference/configuration/specification-crd-branch.md)
- [Sauvegarde, PITR et branchement MariaDB](../../04-explications/vue-architecture/architecture-sauvegarde-pitr-branching.md)
