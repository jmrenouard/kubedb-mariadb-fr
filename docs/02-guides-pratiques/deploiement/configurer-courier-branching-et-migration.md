# Installer et configurer KubeDB Courier pour le branchement et la migration

Cette procédure installe KubeDB Courier en mode mono-cluster ou multi-cluster
OCM.
Elle prépare le branchement CSI et la migration CDC pour MySQL et MariaDB.

## Prérequis

- Disposez d'un cluster Kubernetes `>= 1.26.0` avec KubeDB `v2026.11.15` et une
  licence valide.
- Configurez un pilote CSI CoW (Ceph RBD ou équivalent) avec les CRD
  `VolumeSnapshot` installés.
- Pour le mode multi-cluster, disposez d'un hub Open Cluster Management (OCM)
  et des contextes `hub`, `source` et `target`.
- Vérifiez que les clusters `source` et `target` partagent le même backend
  Ceph RBD joignable sur le réseau.

## Consignes de sécurité

**ATTENTION :** Ne déployez jamais deux contrôleurs Courier actifs dans un même
cluster.
Désactivez `kubedb-courier.enabled=false` sur les clusters gérés avant
d'activer l'addon OCM.

**ATTENTION :** Un rafraîchissement de branche écrase les écritures locales
de la branche et redémarre la cible.
Planifiez `spec.schedule.cron` hors des plages d'utilisation critique de la
branche.

**ATTENTION :** Activez `spec.resetRootPassword: true` pour chaque branche hors
production.
Sans cette option, Courier copie le mot de passe `root` de la source dans le
Secret cible.

## Étapes

### Installer Courier en mode mono-cluster

1. Pour une nouvelle installation KubeDB, activez le sous-chart
   `kubedb-courier` dès `helm install` :

    ```bash
    helm install kubedb oci://ghcr.io/appscode-charts/kubedb \
      --version v2026.11.15 \
      --namespace kubedb --create-namespace \
      --set-file global.license=/path/to/license.txt \
      --set kubedb-courier.enabled=true \
      --wait --burst-limit=10000
    ```

2. Pour une release existante, appliquez d'abord les CRD de branchement et de
   migration MySQL et MariaDB avec `--server-side` :

    ```bash
    kubectl apply --server-side \
      -f https://raw.githubusercontent.com/kubedb/apimachinery/refs/heads/master/crds/courier.kubedb.com_branches.yaml \
      -f https://raw.githubusercontent.com/kubedb/apimachinery/refs/heads/master/crds/courier.kubedb.com_branchworks.yaml \
      -f https://raw.githubusercontent.com/kubedb/apimachinery/refs/heads/master/crds/courier.kubedb.com_mysqlmigrations.yaml \
      -f https://raw.githubusercontent.com/kubedb/apimachinery/refs/heads/master/crds/courier.kubedb.com_mariadbmigrations.yaml
    ```

    **NOTE :** Helm ne met pas à jour les CRD du dossier `crds/` lors d'un
    `helm upgrade`. Utilisez une révision alignée sur votre version opérateur.

3. Mettez à jour la release KubeDB existante avec `--reuse-values` :

    ```bash
    helm upgrade kubedb oci://ghcr.io/appscode-charts/kubedb \
      --version v2026.11.15 \
      --namespace kubedb \
      --reuse-values \
      --set kubedb-courier.enabled=true \
      --wait --burst-limit=10000
    ```

    **NOTE :** Pour cibler une image spécifique, définissez
    `kubedb-courier.image.tag` et `kubedb-provisioner.operator.tag`.

### Configurer le stockage CoW et les instantanés CSI

1. Vérifiez la `StorageClass` `ceph-rbd` et les CRD `VolumeSnapshot` sur le
   cluster :

    ```bash
    kubectl get storageclass ceph-rbd -o yaml
    kubectl get crd volumesnapshots.snapshot.storage.k8s.io \
      volumesnapshotcontents.snapshot.storage.k8s.io \
      volumesnapshotclasses.snapshot.storage.k8s.io
    ```

2. Créez la `VolumeSnapshotClass` `ceph-rbd-snapclass` avec le même `driver`
   que le `provisioner` de votre `StorageClass` :

    ```yaml
    apiVersion: snapshot.storage.k8s.io/v1
    kind: VolumeSnapshotClass
    metadata:
      name: ceph-rbd-snapclass
      annotations:
        snapshot.storage.kubernetes.io/is-default-class: "true"
    driver: rbd.csi.ceph.com
    deletionPolicy: Delete
    parameters:
      csi.storage.k8s.io/snapshotter-secret-name: rook-csi-rbd-provisioner
      csi.storage.k8s.io/snapshotter-secret-namespace: rook-ceph
    ```

    ```bash
    kubectl apply -f ceph-rbd-snapclass.yaml
    ```

3. Si vos bases utilisent plusieurs volumes de données, vérifiez la présence
   d'une `VolumeGroupSnapshotClass` compatible :

    ```bash
    kubectl get volumegroupsnapshotclass
    ```

    **NOTE :** Sans `VolumeGroupSnapshotClass` compatible, Courier crée des
    `VolumeSnapshot` individuels non atomiques entre volumes.

### Installer Courier en mode multi-cluster avec OCM

1. Vérifiez sur `hub` que `source` et `target` affichent `JOINED=True` et
   `AVAILABLE=True` :

    ```bash
    kubectl --context hub get managedclusters source target
    ```

2. Vérifiez que `source` et `target` partagent les mêmes `provisioner`,
   `clusterID`, `pool` et `radosNamespace` Ceph RBD :

    ```bash
    for context in source target; do
      kubectl --context "$context" get storageclass ceph-rbd \
        -o jsonpath='{.provisioner}{" "}{.parameters.clusterID}{" "}{.parameters.pool}{" "}{.parameters.radosNamespace}{"\n"}'
    done
    ```

3. Appliquez les CRD `Branch` et `BranchWork` sur `source` et `target` avec
   `--server-side` :

    ```bash
    for context in source target; do
      kubectl --context "$context" apply --server-side \
        -f https://raw.githubusercontent.com/kubedb/apimachinery/refs/heads/master/crds/courier.kubedb.com_branches.yaml \
        -f https://raw.githubusercontent.com/kubedb/apimachinery/refs/heads/master/crds/courier.kubedb.com_branchworks.yaml
    done
    ```

4. Désactivez le sous-chart autonome `kubedb-courier` sur `source` et `target`
   et gardez les CRD :

    ```bash
    for context in source target; do
      helm --kube-context "$context" upgrade kubedb \
        oci://ghcr.io/appscode-charts/kubedb \
        --version v2026.11.15 \
        --namespace kubedb \
        --reuse-values \
        --set kubedb-courier.enabled=false \
        --wait --burst-limit=10000
    done
    ```

5. Installez `kubedb-courier-addon-manager` `v0.8.0` sur le cluster `hub` dans
   `kubedb` :

    ```bash
    helm --kube-context hub upgrade --install kubedb-courier-addon-manager \
      oci://ghcr.io/appscode-charts/kubedb-courier-addon-manager \
      --version v0.8.0 \
      --namespace kubedb --create-namespace \
      --wait
    ```

6. Enregistrez `courier-addons.yaml` et appliquez-le sur `hub` pour déployer
   `courier-agent` sur `source` et `target` :

    ```yaml
    apiVersion: addon.open-cluster-management.io/v1alpha1
    kind: ManagedClusterAddOn
    metadata:
      name: courier
      namespace: source
    spec:
      installNamespace: kubedb
    ---
    apiVersion: addon.open-cluster-management.io/v1alpha1
    kind: ManagedClusterAddOn
    metadata:
      name: courier
      namespace: target
    spec:
      installNamespace: kubedb
    ```

    ```bash
    kubectl --context hub apply -f courier-addons.yaml
    ```

### Exécuter les flux opérateur de migration CDC et de branchement

1. Pour migrer une base MySQL ou MariaDB externe vers KubeDB avec coupure
   minimale :

    - Créez la ressource `MySQLMigration` ou `MariaDBMigration` avec la source
      et la cible KubeDB.
    - Laissez Courier copier le schéma, charger l'instantané initial puis
      répliquer les changements en flux CDC.
    - Lorsque le retard de flux approche zéro, arrêtez les écritures sur la
      base source.
    - Attendez que le retard atteigne exactement zéro, puis basculez les points
      de connexion applicatifs vers la cible KubeDB.

2. Pour configurer le rafraîchissement planifié, la réinitialisation du mot de
   passe `root` et les `postActions`, appliquez un manifeste `Branch` :

    ```yaml
    apiVersion: courier.kubedb.com/v1alpha1
    kind: Branch
    metadata:
      name: staging-branch
      namespace: demo
    spec:
      source:
        databaseRef:
          apiGroup: kubedb.com
          kind: MariaDB
          name: source-mariadb
        namespace: demo
      target:
        namespace: dev
        name: staging-branch
        storageClassName: ceph-rbd
      volumeSnapshotClassName: ceph-rbd-snapclass
      schedule:
        cron: "CRON_TZ=Etc/UTC 0 2 * * *"
      historyLimit:
        success: 3
        failed: 2
      resetRootPassword: true
      postActions:
        - image: mariadb:12.3
          jobDefaults:
            imagePullPolicy: IfNotPresent
            backoffLimit: 3
            activeDeadlineSeconds: 900
            ttlSecondsAfterFinished: 3600
          jobTemplate:
            metadata:
              labels:
                branch-action: anonymize
            spec:
              args:
                - sh
                - -c
                - "mariadb -h $DB_HOST -u $DB_USER -p$DB_PASSWORD -e 'SELECT 1;'"
      deletionPolicy: Delete
    ```

    **NOTE :** Courier exécute `resetRootPassword` avant `postActions`, puis
    passe la branche à `Ready`. Chaque rafraîchissement rejoue ces deux étapes.

## Vérification

1. En mode mono-cluster, vérifiez les CRD, le déploiement Courier et la
   `VolumeSnapshotClass` :

    ```bash
    kubectl get crd branches.courier.kubedb.com branchworks.courier.kubedb.com
    kubectl -n kubedb rollout status deployment \
      -l app.kubernetes.io/name=kubedb-courier --timeout=5m
    kubectl get storageclass ceph-rbd
    kubectl get volumesnapshotclass
    ```

2. En mode multi-cluster OCM, vérifiez le manager sur `hub`, les addons et les
   agents `courier-agent` sur `source` et `target` :

    ```bash
    kubectl --context hub -n kubedb rollout status \
      deployment/kubedb-courier-addon-manager --timeout=5m
    kubectl --context hub get clustermanagementaddon courier
    kubectl --context hub get addontemplate
    kubectl --context hub -n source get managedclusteraddon courier -o yaml
    kubectl --context hub -n target get managedclusteraddon courier -o yaml
    kubectl --context source -n kubedb rollout status \
      deployment/courier-agent --timeout=5m
    kubectl --context target -n kubedb rollout status \
      deployment/courier-agent --timeout=5m
    ```

3. Consultez les journaux des agents et confirmez la présence des CRD `Branch`
   sur les trois clusters :

    ```bash
    kubectl --context source -n kubedb logs deployment/courier-agent --tail=100
    kubectl --context target -n kubedb logs deployment/courier-agent --tail=100
    for context in hub source target; do
      kubectl --context "$context" get crd \
        branches.courier.kubedb.com branchworks.courier.kubedb.com
    done
    ```

## Retour arrière

1. En mode mono-cluster, désactivez le sous-chart `kubedb-courier` dans la
   release `kubedb` :

    ```bash
    helm upgrade kubedb oci://ghcr.io/appscode-charts/kubedb \
      --version v2026.11.15 \
      --namespace kubedb \
      --reuse-values \
      --set kubedb-courier.enabled=false \
      --wait --burst-limit=10000
    ```

2. En mode multi-cluster OCM, supprimez les `ManagedClusterAddOn` puis
   désinstallez `kubedb-courier-addon-manager` sur `hub` :

    ```bash
    kubectl --context hub delete -f courier-addons.yaml --ignore-not-found
    helm --kube-context hub uninstall kubedb-courier-addon-manager \
      --namespace kubedb
    ```

3. Supprimez `ceph-rbd-snapclass` uniquement si aucune ressource `Branch` ni
   aucun `VolumeSnapshot` actif ne l'utilise.

## Voir aussi

- [Migrer une base MariaDB vers KubeDB](migrer-base-mariadb.md)
- [Créer et rafraîchir des branches MariaDB](../exploitation/creer-et-rafraichir-branches-mariadb.md)
- [Isoler les identifiants de branche et post-actions](../securite/isoler-identifiants-branche-et-post-actions.md)
- [Spécification du CRD Branch](../../03-reference/configuration/specification-crd-branch.md)
- [Architecture opérateur de Courier et Supervisor](../../04-explications/vue-architecture/architecture-courier-et-recommandations-operateur.md)
