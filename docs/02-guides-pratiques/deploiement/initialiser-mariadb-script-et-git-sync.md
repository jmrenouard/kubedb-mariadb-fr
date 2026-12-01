# Initialiser MariaDB par scripts SQL ou synchronisation Git

Cette procédure initialise MariaDB `12.3.2` avec des scripts `.sql`, `.sh` ou
`.sql.gz`.
Les scripts proviennent d'un `ConfigMap` ou d'un dépôt Git avec `git-sync`.

## Prérequis

- Disposez d'un cluster Kubernetes accessible avec `kubectl`.
- Installez l'opérateur KubeDB `v2026.11.15` dans le cluster.
- Vérifiez la disponibilité de la `StorageClass` nommée `standard`.
- Pour un dépôt Git privé, préparez une clé SSH ou un jeton PAT Git.

## Consignes de sécurité

**ATTENTION :** Ne stockez aucun jeton PAT ni aucune clé privée SSH dans un
`ConfigMap` ou un manifeste `MariaDB`.
Utilisez un Secret Kubernetes référencé par `authSecret`.

**ATTENTION :** Vérifiez le contenu de chaque script SQL avant le déploiement.
KubeDB exécute tous les scripts du dossier racine par ordre alphabétique.

## Étapes

### Préparer l'espace de noms

1. Créez l'espace de noms isolé `demo` :

    ```bash
    kubectl create ns demo
    ```

### Option A : initialiser depuis un ConfigMap

1. Créez le `ConfigMap` `md-init-script` à partir du fichier `init.sql` :

    ```bash
    kubectl create configmap -n demo md-init-script \
      --from-literal=init.sql="$(curl -fsSL \
      https://github.com/kubedb/mysql-init-scripts/raw/master/init.sql)"
    ```

2. Enregistrez le manifeste dans `mariadb-init-script.yaml` :

    ```yaml
    apiVersion: kubedb.com/v1
    kind: MariaDB
    metadata:
      name: sample-mariadb
      namespace: demo
    spec:
      version: "12.3.2"
      storage:
        storageClassName: "standard"
        accessModes:
          - ReadWriteOnce
        resources:
          requests:
            storage: 1Gi
      init:
        script:
          configMap:
            name: md-init-script
      deletionPolicy: WipeOut
    ```

3. Appliquez le manifeste dans l'espace de noms `demo` :

    ```bash
    kubectl create -f mariadb-init-script.yaml
    ```

**NOTE :** Seuls les fichiers `.sql`, `.sql.gz` et `.sh` placés à la racine du
volume s'exécutent.
Les fichiers placés dans des sous-dossiers sont ignorés.

### Option B : initialiser depuis un dépôt Git public

1. Enregistrez `git-sync-public.yaml` avec `spec.init.script.git` :

    ```yaml
    apiVersion: kubedb.com/v1
    kind: MariaDB
    metadata:
      name: sample-mariadb
      namespace: demo
    spec:
      init:
        script:
          scriptPath: "current"
          git:
            args:
              - --repo=https://github.com/kubedb/mysql-init-scripts
              - --link=current
              - --root=/root
              # Terminate after one successful sync
              - --one-time
      version: "12.3.2"
      storage:
        accessModes:
          - ReadWriteOnce
        resources:
          requests:
            storage: 1Gi
      deletionPolicy: WipeOut
    ```

2. Appliquez le manifeste `git-sync-public.yaml` :

    ```bash
    kubectl create -f git-sync-public.yaml
    ```

**NOTE :** La valeur du drapeau `--link` doit correspondre exactement à
`spec.init.script.scriptPath`.

### Option C : initialiser depuis un dépôt Git privé en SSH

1. Exportez le nom d'hôte Git et récupérez ses clés d'hôte :

    ```bash
    export YOUR_GIT_HOST=github.com
    ssh-keyscan $YOUR_GIT_HOST > /tmp/known_hosts
    ```

2. Créez le Secret `git-creds` avec la clé privée SSH et `known_hosts` :

    ```bash
    kubectl create secret generic -n demo git-creds \
      --from-file=ssh=$HOME/.ssh/id_rsa \
      --from-file=known_hosts=/tmp/known_hosts
    ```

3. Enregistrez et appliquez `git-sync-ssh.yaml` avec `runAsUser: 65533` :

    ```yaml
    apiVersion: kubedb.com/v1
    kind: MariaDB
    metadata:
      name: sample-mariadb
      namespace: demo
    spec:
      init:
        script:
          scriptPath: "current"
          git:
            args:
              # Update with your private SSH repository URL
              - --repo=<your-ssh-repo-url>
              - --link=current
              - --root=/root
              # Terminate after one successful sync
              - --one-time
            authSecret:
              name: git-creds
            # Run as dedicated non-root git-sync user
            securityContext:
              runAsUser: 65533
      version: "12.3.2"
      storage:
        accessModes:
          - ReadWriteOnce
        resources:
          requests:
            storage: 1Gi
      deletionPolicy: WipeOut
    ```

    ```bash
    kubectl apply -f git-sync-ssh.yaml
    ```

### Option D : initialiser depuis un dépôt Git privé avec un PAT

1. Créez un jeton d'accès personnel (PAT) en lecture sur votre serveur Git.

2. Créez le Secret Kubernetes `git-pat` avec ce jeton :

    ```bash
    kubectl create secret generic -n demo git-pat \
      --from-literal=github-pat=<ghp_yourpersonalaccesstoken>
    ```

3. Enregistrez et appliquez `git-sync-pat.yaml` :

    ```yaml
    apiVersion: kubedb.com/v1
    kind: MariaDB
    metadata:
      name: sample-mariadb
      namespace: demo
    spec:
      init:
        script:
          scriptPath: "current"
          git:
            args:
              # Update with your private HTTPS repository URL
              - --repo=<your-https-repo-url>
              - --link=current
              - --root=/root
              - --credential={"url":"https://github.com","username":"<username>","password-file":"/etc/git-secret/github-pat"}
              # Terminate after one successful sync
              - --one-time
            authSecret:
              name: git-pat
            # Run as dedicated non-root git-sync user
            securityContext:
              runAsUser: 65533
      version: "12.3.2"
      storage:
        accessModes:
          - ReadWriteOnce
        resources:
          requests:
            storage: 1Gi
      deletionPolicy: WipeOut
    ```

    ```bash
    kubectl apply -f git-sync-pat.yaml
    ```

## Vérification

1. Attendez que `sample-mariadb` affiche `Ready` et `spec.init.initialized:
   true` :

    ```bash
    kubectl get mariadb -n demo sample-mariadb -o yaml
    ```

2. Ouvrez une session MariaDB dans `sample-mariadb-0` :

    ```bash
    kubectl exec -it -n demo sample-mariadb-0 -- bash
    mariadb -u${MYSQL_ROOT_USERNAME} -p${MYSQL_ROOT_PASSWORD}
    ```

3. Vérifiez les tables créées par les scripts dans la base `mysql` :

    ```sql
    USE mysql;
    SELECT * FROM kubedb_table;
    SELECT * FROM demo_table;
    ```

4. Confirmez la présence des lignes `name1`, `name2` et `name3`.

## Retour arrière

1. Supprimez la ressource `MariaDB` si un script échoue :

    ```bash
    kubectl delete mariadb -n demo sample-mariadb
    ```

2. Supprimez les secrets, le `ConfigMap` et l'espace de noms `demo` :

    ```bash
    kubectl delete secret -n demo git-pat git-creds --ignore-not-found
    kubectl delete configmap -n demo md-init-script --ignore-not-found
    kubectl delete ns demo
    ```

## Sections associées

- [Spécification MariaDB et AppBinding](../../03-reference/configuration/specification-mariadb-et-appbinding.md)
- [Cycle de vie MariaDB dans KubeDB](../../04-explications/vue-architecture/cycle-de-vie-kubedb-mariadb.md)
