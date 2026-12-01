# Déployer un cluster MariaDB Galera distribué multi-cluster

Cette procédure déploie un cluster MariaDB `12.3.2` Galera distribué sur deux
clusters Kubernetes avec Open Cluster Management (OCM) et KubeSlice.

## Prérequis

- Disposez de deux clusters Kubernetes `1.26` ou plus (`demo-controller` et
  `demo-worker`).
- Prévoyez au moins `4 vCPU` et `16 Go` de RAM par nœud.
- Installez `kubectl`, `helm` et `clusteradm` sur votre poste.
- Configurez `KUBECONFIG` avec les contextes `demo-controller` et `demo-worker`.
- Vérifiez la disponibilité d'une `StorageClass` persistante sur chaque cluster.

## Consignes de sécurité

**ATTENTION :** Indiquez l'interface réseau exacte de chaque nœud passerelle
dans `registration.yaml`.
Une interface incorrecte bloque le tunnel WireGuard et empêche la réplication.

**ATTENTION :** Mettez à jour et redémarrez CoreDNS sur tous les clusters avant
d'installer KubeDB.
Sans résolution `*.slice.local`, les nœuds Galera ne forment aucun quorum.

**ATTENTION :** Ne définissez pas `deletionPolicy: WipeOut` en production.
Cette politique supprime les volumes et efface toutes les données.

## Étapes

### Initialiser le hub OCM et joindre les spokes

1. Listez les contextes Kubernetes disponibles :

    ```bash
    kubectl config get-contexts
    ```

2. Initialisez le hub OCM sur `demo-controller` :

    ```bash
    kubectl config use-context demo-controller
    clusteradm init --wait --feature-gates=ManifestWorkReplicaSet=true
    ```

3. Vérifiez que les pods `open-cluster-management-hub` affichent
   `1/1 Running` :

    ```bash
    kubectl get pods -n open-cluster-management-hub
    ```

4. Obtenez le jeton d'enregistrement OCM sur le hub :

    ```bash
    clusteradm get token
    ```

5. Joignez le cluster spoke `demo-worker` au hub avec `RawFeedbackJsonString` :

    ```bash
    kubectl config use-context demo-worker
    clusteradm join \
      --hub-token <Your_Clusteradm_Join_Token> \
      --hub-apiserver https://<hub-apiserver-ip>:6443 \
      --cluster-name demo-worker \
      --feature-gates=RawFeedbackJsonString=true
    ```

6. Acceptez le cluster `demo-worker` depuis `demo-controller` :

    ```bash
    kubectl config use-context demo-controller
    clusteradm accept --clusters demo-worker
    ```

7. Enregistrez aussi `demo-controller` comme spoke et acceptez-le :

    ```bash
    clusteradm join \
      --hub-token <Your_Clusteradm_Join_Token> \
      --hub-apiserver https://<hub-apiserver-ip>:6443 \
      --cluster-name demo-controller \
      --feature-gates=RawFeedbackJsonString=true
    clusteradm accept --clusters demo-controller
    ```

8. Vérifiez les clusters enregistrés et les agents sur chaque cluster :

    ```bash
    kubectl get managedclusters
    kubectl get klusterlet klusterlet -o jsonpath='{.spec.clusterName}'
    kubectl get pods -n open-cluster-management-agent
    ```

### Configurer WorkConfiguration sur chaque spoke

1. Appliquez le patch `Klusterlet` sur `demo-controller` et sur `demo-worker` :

    ```bash
    kubectl patch klusterlet klusterlet --type=merge -p '{
      "spec": {
        "workConfiguration": {
          "featureGates": [
            {"feature": "RawFeedbackJsonString", "mode": "Enable"}
          ],
          "hubKubeAPIBurst": 100,
          "hubKubeAPIQPS": 50,
          "kubeAPIBurst": 100,
          "kubeAPIQPS": 50
        }
      }
    }'
    ```

2. Vérifiez les valeurs appliquées dans le manifeste `Klusterlet` :

    ```bash
    kubectl get klusterlet klusterlet -o yaml
    ```

### Installer KubeSlice et créer le slice réseau

1. Récupérez l'adresse du serveur API Kubernetes sur `demo-controller` :

    ```bash
    kubectl config use-context demo-controller
    kubectl cluster-info | grep 'Kubernetes control plane'
    ```

2. Créez le fichier `controller.yaml` avec l'adresse du serveur API du hub :

    ```yaml
    kubeslice:
      controller:
        loglevel: info
        rbacResourcePrefix: kubeslice-rbac
        projectnsPrefix: kubeslice
        endpoint: https://<hub-apiserver-ip>:6443
    ```

3. Installez `kubeslice-controller` avec Helm sur `demo-controller` :

    ```bash
    helm upgrade -i kubeslice-controller \
      oci://ghcr.io/appscode-charts/kubeslice-controller \
      --version v2026.1.15 \
      -f controller.yaml \
      --namespace kubeslice-controller \
      --create-namespace \
      --set ocm.enabled=true \
      --wait --burst-limit=10000 --debug
    ```

4. Créez et appliquez le projet KubeSlice dans `project.yaml` :

    ```yaml
    apiVersion: controller.kubeslice.io/v1alpha1
    kind: Project
    metadata:
      name: demo-distributed-mariadb
      namespace: kubeslice-controller
    spec:
      serviceAccount:
        readWrite:
          - admin
    ```

    ```bash
    kubectl apply -f project.yaml
    kubectl get sa -n kubeslice-demo-distributed-mariadb
    ```

5. Ajoutez le label passerelle sur un nœud de `demo-controller` et de
   `demo-worker` :

    ```bash
    kubectl label node <node-name> kubeslice.io/node-type=gateway
    ```

6. Relevez l'interface réseau principale sur chaque nœud passerelle :

    ```bash
    ip route get 8.8.8.8 | awk '{ print $5 }'
    ```

7. Créez `registration.yaml` avec l'interface exacte de chaque cluster :

    ```yaml
    apiVersion: controller.kubeslice.io/v1alpha1
    kind: Cluster
    metadata:
      name: demo-controller
      namespace: kubeslice-demo-distributed-mariadb
    spec:
      # Replace with output of ip route command on demo-controller
      networkInterface: <demo-controller-interface>
      clusterProperty: {}
    ---
    apiVersion: controller.kubeslice.io/v1alpha1
    kind: Cluster
    metadata:
      name: demo-worker
      namespace: kubeslice-demo-distributed-mariadb
    spec:
      # Replace with output of ip route command on demo-worker
      networkInterface: <demo-worker-interface>
      clusterProperty: {}
    ---
    apiVersion: addon.open-cluster-management.io/v1alpha1
    kind: ManagedClusterAddOn
    metadata:
      name: kubeslice
      namespace: demo-controller
    spec:
      installNamespace: kubeslice-system
      configs:
        - name: demo-controller
          namespace: kubeslice-demo-distributed-mariadb
          group: controller.kubeslice.io
          resource: clusters
    ---
    apiVersion: addon.open-cluster-management.io/v1alpha1
    kind: ManagedClusterAddOn
    metadata:
      name: kubeslice
      namespace: demo-worker
    spec:
      installNamespace: kubeslice-system
      configs:
        - name: demo-worker
          namespace: kubeslice-demo-distributed-mariadb
          group: controller.kubeslice.io
          resource: clusters
    ```

8. Appliquez `registration.yaml` sur `demo-controller` et attendez
   `kubeslice-operator` à `2/2 Running` sur les deux clusters :

    ```bash
    kubectl apply -f registration.yaml
    kubectl get managedclusteraddon -A
    kubectl get pods -n kubeslice-system --watch
    ```

9. Créez et appliquez `sliceconfig.yaml` pour intégrer `demo` et `kubedb` :

    ```yaml
    apiVersion: controller.kubeslice.io/v1alpha1
    kind: SliceConfig
    metadata:
      name: demo-slice
      namespace: kubeslice-demo-distributed-mariadb
    spec:
      sliceSubnet: 10.1.0.0/16
      maxClusters: 16
      sliceType: Application
      sliceGatewayProvider:
        sliceGatewayType: Wireguard
        sliceCaType: Local
      sliceIpamType: Local
      rotationInterval: 60
      vpnConfig:
        cipher: AES-128-CBC
      clusters:
        - demo-controller
        - demo-worker
      qosProfileDetails:
        queueType: HTB
        priority: 1
        tcType: BANDWIDTH_CONTROL
        bandwidthCeilingKbps: 5120
        bandwidthGuaranteedKbps: 2560
        dscpClass: AF11
      namespaceIsolationProfile:
        applicationNamespaces:
          - namespace: demo
            clusters:
              - '*'
          - namespace: kubedb
            clusters:
              - '*'
        isolationEnabled: false
        allowedNamespaces:
          - namespace: kube-system
            clusters:
              - '*'
    ```

    ```bash
    kubectl apply -f sliceconfig.yaml
    ```

### Configurer CoreDNS sur chaque cluster du slice

1. Relevez l'adresse IP du service `kubeslice-dns` sur chaque cluster :

    ```bash
    kubectl get svc -n kubeslice-system -o wide -l 'app=kubeslice-dns'
    ```

2. Ajoutez le bloc suivant en tête du `Corefile` dans le `ConfigMap` `coredns`
   de `kube-system` :

    ```text
    slice.local:53 {
        errors
        cache 30
        forward . <kubeslice-dns-cluster-ip>
    }
    ```

3. Redémarrez CoreDNS sur chaque cluster du slice :

    ```bash
    kubectl rollout restart deploy/coredns -n kube-system
    ```

### Installer KubeDB avec le support OCM sur le hub

1. Relevez l'UID de `kube-system` et vérifiez la date d'expiration de la
   licence :

    ```bash
    kubectl get ns kube-system -o jsonpath='{.metadata.uid}'
    openssl x509 -noout -enddate -in $HOME/Downloads/kubedb-license-<uid>.txt
    ```

2. Installez KubeDB uniquement sur `demo-controller` avec
   `petset.features.ocm.enabled=true` :

    ```bash
    helm upgrade -i kubedb oci://ghcr.io/appscode-charts/kubedb \
      --version v2026.2.26 \
      --namespace kubedb --create-namespace \
      --set-file global.license=$HOME/Downloads/kubedb-license-<uid>.txt \
      --set petset.features.ocm.enabled=true \
      --wait --burst-limit=10000 --debug
    ```

**NOTE :** Aucune installation KubeDB n'est requise sur `demo-worker` parce que
le hub gère les spokes par OCM.

### Déployer la PlacementPolicy et le cluster MariaDB distribué

1. Enregistrez `pod-placement-policy.yaml` pour répartir les trois réplicas :

    ```yaml
    apiVersion: apps.k8s.appscode.com/v1
    kind: PlacementPolicy
    metadata:
      labels:
        app.kubernetes.io/managed-by: Helm
      name: distributed-mariadb
    spec:
      clusterSpreadConstraint:
        distributionRules:
          - clusterName: demo-controller
            # Optional; omit to use the cluster default storage class
            storageClassName: local-path
            replicaIndices:
              - 0
              - 2
          - clusterName: demo-worker
            # Optional; omit to use the cluster default storage class
            storageClassName: local-path
            replicaIndices:
              - 1
        slice:
          projectNamespace: kubeslice-demo-distributed-mariadb
          sliceName: demo-slice
      nodeSpreadConstraint:
        maxSkew: 1
        whenUnsatisfiable: ScheduleAnyway
      zoneSpreadConstraint:
        maxSkew: 1
        whenUnsatisfiable: ScheduleAnyway
    ```

2. Appliquez la `PlacementPolicy` et créez l'espace de noms `demo` sur le hub :

    ```bash
    kubectl apply -f pod-placement-policy.yaml \
      --context demo-controller --kubeconfig $HOME/.kube/config
    kubectl create namespace demo --context demo-controller
    ```

3. Enregistrez `mariadb.yaml` avec `spec.distributed: true` et
   `version: "12.3.2"` :

    ```yaml
    apiVersion: kubedb.com/v1
    kind: MariaDB
    metadata:
      name: mariadb
      namespace: demo
    spec:
      distributed: true
      deletionPolicy: WipeOut
      replicas: 3
      storage:
        accessModes:
          - ReadWriteOnce
        resources:
          requests:
            storage: 500Mi
      storageType: Durable
      version: "12.3.2"
      podTemplate:
        spec:
          podPlacementPolicy:
            name: distributed-mariadb
    ```

4. Appliquez `mariadb.yaml` sur `demo-controller` :

    ```bash
    kubectl apply -f mariadb.yaml \
      --context demo-controller --kubeconfig $HOME/.kube/config
    ```

## Vérification

1. Vérifiez la ressource `MariaDB`, les pods `mariadb-0` et `mariadb-2` et le
   secret `mariadb-auth` sur `demo-controller` :

    ```bash
    kubectl get md,pods,secret -n demo \
      --context demo-controller --kubeconfig $HOME/.kube/config
    ```

2. Vérifiez le pod `mariadb-1` et le secret `mariadb-auth` sur `demo-worker` :

    ```bash
    kubectl get pods,secrets -n demo \
      --context demo-worker --kubeconfig $HOME/.kube/config
    ```

3. Connectez-vous à `mariadb-0` et vérifiez le statut Galera :

    ```bash
    kubectl exec -it -n demo pod/mariadb-0 --context demo-controller -- bash
    mariadb -uroot -p$MYSQL_ROOT_PASSWORD -hmariadb.demo.svc
    ```

    ```sql
    SHOW STATUS LIKE 'wsrep_cluster_status';
    SHOW STATUS LIKE 'wsrep%';
    ```

4. Confirmez que `wsrep_cluster_status` retourne `Primary` et que
   `wsrep_cluster_size` est égal à `3`.

## Retour arrière

1. Supprimez la ressource `MariaDB` et la `PlacementPolicy` sur
   `demo-controller` :

    ```bash
    kubectl delete mariadb -n demo mariadb --context demo-controller
    kubectl delete placementpolicy distributed-mariadb --context demo-controller
    ```

2. Supprimez `SliceConfig` et les ressources `registration.yaml` si le slice
   n'est plus utilisé :

    ```bash
    kubectl delete -f sliceconfig.yaml --context demo-controller
    kubectl delete -f registration.yaml --context demo-controller
    ```

3. Retirez le bloc `slice.local:53` du `ConfigMap` `coredns` et redémarrez
   CoreDNS sur chaque cluster.

## Sections associées

- [Spécification MariaDB et AppBinding](../../03-reference/configuration/specification-mariadb-et-appbinding.md)
- [Topologies de clustering et distribuées](../../04-explications/vue-architecture/topologies-clustering-et-distribue.md)
- [Mettre à l'échelle horizontalement un cluster](../exploitation/mettre-a-lechelle-horizontalement.md)
