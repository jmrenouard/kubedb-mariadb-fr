# Installer l'opérateur KubeDB en environnement déconnecté (Air-Gapped)

Cette procédure déploie l'opérateur KubeDB `v2026.11.15` (MySQL et MariaDB)
depuis un registre privé en réseau déconnecté.
Elle couvre les scripts de miroir, `global.registryFQDN`, les paramètres
`proxies.*` et les registres privés par instance `MySQL`.

## Prérequis

- Disposez d'un cluster Kubernetes `>= 1.26.0` isolé d'Internet.
- Disposez d'un registre privé OCI accessible par les nœuds (par exemple
  `registry.example.com`).
- Installez Helm 3, `kubectl` et `wget` sur un poste connecté pour le miroir.
- Téléchargez une licence KubeDB hors ligne valide (`license.txt`).
- Vérifiez la disponibilité d'une `StorageClass` `standard` pour le test MySQL.

## Consignes de sécurité

**ATTENTION :** Limitez les identifiants du Secret `docker-registry` au seul
droit de lecture (`pull`).
Un compte doté de droits d'écriture expose les images du registre privé.

**ATTENTION :** Ne déclarez dans `global.insecureRegistries` que les hôtes de
registre interne dotés d'un certificat auto-signé.
Une configuration trop large contourne la validation TLS des images.

**ATTENTION :** Ne publiez jamais les mots de passe du registre dans un script
versionné ou dans les journaux de terminal.

## Étapes

### Copier les images et le chart vers le registre privé

1. Si un poste accède aux registres publics et au registre privé, copiez les
   composants `operator`, `mysql` et `mariadb` avec `copy-images.sh` :

    ```bash
    export IMAGE_REGISTRY=registry.example.com
    for component in operator mysql mariadb; do
      wget https://github.com/kubedb/installer/raw/v2026.11.15/catalog/scripts/${component}/copy-images.sh \
        -O copy-${component}.sh
      chmod +x copy-${component}.sh
      ./copy-${component}.sh
    done
    ```

    **NOTE :** Les scripts téléchargent `crane` automatiquement et copient
    chaque image vers `${IMAGE_REGISTRY}/<chemin-source>` sans le préfixe
    `docker.io/library`.

2. Si le cluster est totalement déconnecté, exportez les archives sur un poste
   connecté puis importez-les dans le réseau isolé :

    ```bash
    # On an internet-connected machine
    for component in operator mysql mariadb; do
      wget https://github.com/kubedb/installer/raw/v2026.11.15/catalog/scripts/${component}/export-images.sh \
        -O export-${component}.sh
      chmod +x export-${component}.sh
      ./export-${component}.sh
      mv images.tar.gz images-${component}.tar.gz
    done

    # Inside the air-gapped network, after transferring the archives
    export IMAGE_REGISTRY=registry.example.com
    for component in operator mysql mariadb; do
      wget https://github.com/kubedb/installer/raw/v2026.11.15/catalog/scripts/${component}/import-images.sh \
        -O import-${component}.sh
      chmod +x import-${component}.sh
      ./import-${component}.sh images-${component}.tar.gz
    done
    ```

    **NOTE :** Les scripts complets `catalog/copy-images.sh`,
    `catalog/export-images.sh` et `catalog/import-images.sh` copient tous les
    moteurs. Les fichiers `imagelist.yaml` listent chaque image minimale.

3. Sur un cluster `k3s` sans registre privé, chargez directement l'archive dans
   `containerd` sur chaque nœud avec `import-into-k3s.sh` :

    ```bash
    ./import-into-k3s.sh images.tar.gz
    ```

    **ATTENTION :** Avec `import-into-k3s.sh`, ne définissez ni
    `global.registryFQDN` ni les valeurs `proxies.*`.
    Le script garde les noms d'images d'origine dans `containerd`.

4. Copiez le chart Helm OCI `kubedb` `v2026.11.15` dans votre registre privé :

    ```bash
    helm pull oci://ghcr.io/appscode-charts/kubedb --version v2026.11.15
    helm push kubedb-v2026.11.15.tgz oci://registry.example.com/appscode-charts
    ```

5. Vérifiez que votre miroir contient les images obligatoires de l'opérateur et
   des moteurs MySQL et MariaDB :

| Registre source | Images ou dépôts requis | Clé proxy |
| --- | --- | --- |
| `ghcr.io` | `appscode/{kubectl-nonroot,petset,sidekick}`, `kubedb/*`, `appscode-images/{mysql,mariadb}` | `proxies.ghcr` |
| `docker.io` | `tianon/toybox`, `mariadb/maxscale` | `proxies.dockerHub` |
| `docker.io/library` | Utilitaires de base (`busybox`) | `proxies.dockerLibrary` |
| `quay.io` | Images auxiliaires de catalogue | `proxies.quay` |
| `registry.k8s.io` | `git-sync` | `proxies.kubernetes` |

### Préparer le fichier values et vérifier les chemins d'images

1. Enregistrez `values-airgapped.yaml` pour activer uniquement `MySQL` et
   `MariaDB` :

    ```yaml
    global:
      featureGates:
        Elasticsearch: false
        Kafka: false
        MariaDB: true
        MongoDB: false
        MySQL: true
        Postgres: false
        Redis: false
    ```

2. Générez les manifestes avec `helm template` pour vérifier que chaque ligne
   `image:` pointe vers `registry.example.com` :

    ```bash
    helm template kubedb oci://registry.example.com/appscode-charts/kubedb \
      --version v2026.11.15 \
      --namespace kubedb --create-namespace \
      --values values-airgapped.yaml \
      --set global.registryFQDN=registry.example.com \
      --set kubedb-catalog.proxies.ghcr=registry.example.com \
      --set kubedb-catalog.proxies.dockerHub=registry.example.com \
      --set kubedb-catalog.proxies.dockerLibrary=registry.example.com \
      --set kubedb-catalog.proxies.quay=registry.example.com \
      --set kubedb-catalog.proxies.kubernetes=registry.example.com \
      --set kubedb-kubestash-catalog.proxies.ghcr=registry.example.com \
      --set kubedb-kubestash-catalog.proxies.dockerHub=registry.example.com \
      --set kubedb-kubestash-catalog.proxies.dockerLibrary=registry.example.com \
      --set kubedb-kubestash-catalog.proxies.quay=registry.example.com \
      --set kubedb-kubestash-catalog.proxies.kubernetes=registry.example.com \
      | grep 'image:' | sort | uniq
    ```

3. Si une ligne affiche encore `ghcr.io/...` ou `docker.io/...`, ajoutez la clé
   `proxies.*` correspondante sur `kubedb-catalog` et
   `kubedb-kubestash-catalog`.

    **NOTE :** Si votre registre sépare chaque source par sous-chemin, utilisez
    par exemple `registry.example.com/ghcr` ou `registry.example.com/dockerhub`.

### Installer KubeDB depuis le registre privé

1. Si le registre exige une authentification, créez l'espace de noms `kubedb`
   et un Secret `docker-registry` nommé `myregistrykey` :

    ```bash
    kubectl create namespace kubedb
    kubectl create secret docker-registry myregistrykey -n kubedb \
      --docker-server=registry.example.com \
      --docker-username=<registry-user> \
      --docker-email=<registry-email> \
      --docker-password=<registry-password>
    ```

2. Installez KubeDB avec `global.registryFQDN` et tous les paramètres
   `proxies.*` sur les deux catalogues :

    ```bash
    helm upgrade -i kubedb oci://registry.example.com/appscode-charts/kubedb \
      --version v2026.11.15 \
      --namespace kubedb --create-namespace \
      --set-file global.license=/path/to/the/license.txt \
      --values values-airgapped.yaml \
      --set global.registryFQDN=registry.example.com \
      --set kubedb-catalog.proxies.ghcr=registry.example.com \
      --set kubedb-catalog.proxies.dockerHub=registry.example.com \
      --set kubedb-catalog.proxies.dockerLibrary=registry.example.com \
      --set kubedb-catalog.proxies.quay=registry.example.com \
      --set kubedb-catalog.proxies.kubernetes=registry.example.com \
      --set kubedb-kubestash-catalog.proxies.ghcr=registry.example.com \
      --set kubedb-kubestash-catalog.proxies.dockerHub=registry.example.com \
      --set kubedb-kubestash-catalog.proxies.dockerLibrary=registry.example.com \
      --set kubedb-kubestash-catalog.proxies.quay=registry.example.com \
      --set kubedb-kubestash-catalog.proxies.kubernetes=registry.example.com \
      --set global.imagePullSecrets[0].name=myregistrykey \
      --wait --burst-limit=10000 --debug
    ```

    **NOTE :** `proxies.dockerHub` réécrit par exemple `docker.io/tianon/toybox`
    pour l'opérateur et `docker.io/mariadb/maxscale` pour MariaDB MaxScale.

3. Si le registre privé utilise un certificat auto-signé, ajoutez l'option
   suivante à `helm upgrade` :

    ```bash
    --set global.insecureRegistries[0]=registry.example.com
    ```

### Configurer un registre privé dédié pour une base MySQL

1. Listez les images des objets `MySQLVersion` non dépréciés dans le cluster :

    ```bash
    kubectl get mysqlversions -n kube-system \
      -o=custom-columns=NAME:.metadata.name,VERSION:.spec.version,DB_IMAGE:.spec.db.image,EXPORTER_IMAGE:.spec.exporter.image,REPLICATION_MODE_DETECTOR_IMAGE:.spec.replicationModeDetector.image,INITCONTAINER_IMAGE:.spec.initContainer.image,DEPRECATED:.spec.deprecated
    ```

2. Enregistrez un objet `MySQLVersion` personnalisé dans
   `mysql-version-private.yaml`.
   Remplacez `PRIVATE_REGISTRY` par votre hôte :

    ```yaml
    apiVersion: catalog.kubedb.com/v1alpha1
    kind: MySQLVersion
    metadata:
      name: 8.4.8
    spec:
      coordinator:
        image: PRIVATE_REGISTRY/mysql-coordinator:v0.4.0-2-g49a2d26-dirty_linux_amd64
      db:
        image: PRIVATE_REGISTRY/mysql:8.4.8
      distribution: Official
      exporter:
        image: PRIVATE_REGISTRY/mysqld-exporter:v0.13.1
      initContainer:
        image: PRIVATE_REGISTRY/mysql-init:8.4.8_linux_amd64
      podSecurityPolicies:
        databasePolicyName: mysql-db
      replicationModeDetector:
        image: PRIVATE_REGISTRY/replication-mode-detector:v0.13.0
      stash:
        addon:
          backupTask:
            name: mysql-backup-8.0.21
          restoreTask:
            name: mysql-restore-8.0.21
      updateConstraints:
        denylist:
          groupReplication:
            - "< 8.4.8"
          standalone:
            - "< 8.4.8"
      version: 8.4.8
    ```

3. Appliquez le catalogue `MySQLVersion` personnalisé :

    ```bash
    kubectl apply -f mysql-version-private.yaml
    ```

4. Créez l'espace de noms `demo` et le Secret `myregistrykey` de type
   `docker-registry` :

    ```bash
    kubectl create ns demo
    kubectl create secret docker-registry -n demo myregistrykey \
      --docker-server=DOCKER_REGISTRY_SERVER \
      --docker-username=DOCKER_USER \
      --docker-email=DOCKER_EMAIL \
      --docker-password=DOCKER_PASSWORD
    ```

5. Enregistrez `mysql-pvt-reg.yaml` avec `imagePullSecrets` et appliquez-le :

    ```yaml
    apiVersion: kubedb.com/v1
    kind: MySQL
    metadata:
      name: mysql-pvt-reg
      namespace: demo
    spec:
      version: "9.7.1"
      storage:
        storageClassName: "standard"
        accessModes:
          - ReadWriteOnce
        resources:
          requests:
            storage: 1Gi
      podTemplate:
        spec:
          imagePullSecrets:
            - name: myregistrykey
    ```

    ```bash
    kubectl apply -f mysql-pvt-reg.yaml
    ```

## Vérification

1. Vérifiez que les pods de l'opérateur KubeDB tournent sans erreur
   `ImagePullBackOff` :

    ```bash
    kubectl get pods -n kubedb -l "app.kubernetes.io/instance=kubedb"
    ```

2. Vérifiez que chaque image chargée par les pods opérateur commence par
   `registry.example.com` :

    ```bash
    kubectl get pods -n kubedb \
      -o jsonpath='{range .items[*].spec.containers[*]}{.image}{"\n"}{end}' \
      | sort | uniq
    ```

3. Vérifiez que le pod `mysql-pvt-reg-0` atteint l'état `1/1 Running` :

    ```bash
    kubectl get pods -n demo
    kubectl describe pod -n demo mysql-pvt-reg-0
    ```

## Retour arrière

1. Supprimez l'instance de test `mysql-pvt-reg` et l'espace de noms `demo` :

    ```bash
    kubectl patch -n demo mysql/mysql-pvt-reg \
      -p '{"spec":{"deletionPolicy":"WipeOut"}}' --type="merge"
    kubectl delete -n demo mysql/mysql-pvt-reg
    kubectl delete ns demo
    ```

2. Pour retirer l'opérateur KubeDB, désinstallez la release Helm et supprimez
   le Secret `myregistrykey` dans `kubedb` :

    ```bash
    helm uninstall kubedb --namespace kubedb
    kubectl delete secret myregistrykey -n kubedb --ignore-not-found
    ```

3. Si besoin, restaurez la ressource `MySQLVersion` `8.4.8` fournie par le
   chart `kubedb-catalog`.

## Voir aussi

- [Installer KubeDB avec Helm 3 ou YAML](installer-operateur-kubedb-helm.md)
- [Déployer MariaDB depuis un registre privé](deployer-depuis-registre-prive.md)
- [Valeurs Helm et paramètres air-gapped de l'opérateur](../../03-reference/configuration/valeurs-helm-et-feature-gates-operateur.md)
- [Dépannage de l'installation de l'opérateur](../../03-reference/codes-erreurs/depannage-installation-operateur.md)
