# Activer les NetworkPolicies de l'opérateur et le RBAC personnalisé MySQL

Cette procédure active les politiques réseau KubeDB (`kubernetes` ou `cilium`),
configure GKE (`cluster-admin` et port `8443/tcp`), applique un RBAC MySQL
personnalisé et accorde `SYS_NICE`.

## Prérequis

- Disposez d'un cluster Kubernetes `>= 1.26.0` avec un CNI compatible
  `NetworkPolicy` ou Cilium.
- Installez l'opérateur KubeDB `v2026.11.15` avec
  `global.featureGates.MySQL=true`.
- Pour GKE, installez `gcloud` et disposez des droits IAM pour créer des règles
  de pare-feu.
- Vérifiez la disponibilité d'une `StorageClass` `standard` pour les tests
  MySQL.

## Consignes de sécurité

**ATTENTION :** Ne bloquez aucun des cinq flux internes obligatoires si vous
gérez vos propres politiques réseau.
Un blocage casse la réconciliation, le basculement primaire ou les sauvegardes.

**ATTENTION :** Accordez uniquement les droits minimaux au `Role` lié à un
`ServiceAccount` MySQL existant.
Lorsque le `ServiceAccount` existe déjà, KubeDB ne gère pas ses droits RBAC.

**ATTENTION :** Ajoutez uniquement `SYS_NICE` avec `drop: ["ALL"]` si l'erreur
`mbind: Operation not permitted` survient.
L'ajout d'autres capacités Linux élargit la surface d'attaque du conteneur.

## Étapes

### Activer les NetworkPolicies de l'opérateur KubeDB

1. Enregistrez `values-networkpolicy.yaml` avec `enabled: true` et choisissez
   `flavor: kubernetes` ou `flavor: cilium` :

    ```yaml
    global:
      networkPolicy:
        enabled: true
        # Accepted values: "kubernetes" (default) or "cilium"
        flavor: kubernetes
    ```

    **NOTE :** `kubernetes` génère des `NetworkPolicy` (`networking.k8s.io`).
    `cilium` génère des `CiliumNetworkPolicy` pour les clusters sous Cilium CNI.

2. Appliquez la configuration avec Helm 3 et `--reuse-values` :

    ```bash
    helm upgrade -i kubedb oci://ghcr.io/appscode-charts/kubedb \
      --version v2026.11.15 \
      --namespace kubedb --create-namespace \
      --reuse-values \
      --set global.networkPolicy.enabled=true \
      --set global.networkPolicy.flavor=kubernetes \
      --wait --burst-limit=10000 --debug
    ```

3. Vérifiez que vos politiques réseau autorisent les cinq flux internes requis :

| Numéro | Source | Destination | Usage obligatoire |
| --- | --- | --- | --- |
| 1 | Opérateur KubeDB | `kube-apiserver` | Réconciliation des ressources et webhooks |
| 2 | Opérateur KubeDB | Pods de base de données | Contrôles de santé |
| 3 | Pods de base de données | `kube-apiserver` | Mise à jour du label primaire au basculement |
| 4 | Jobs et pods de sauvegarde | Pods BDD, disques nœud, stockage objet | Sauvegardes vers S3, MinIO ou équivalent |
| 5 | Pods de base de données | DNS du cluster | Résolution des services internes |

### Configurer le RBAC et le pare-feu sur GKE

1. Sur un cluster GKE, attribuez le rôle `cluster-admin` à votre compte
   `gcloud` avant d'installer KubeDB :

    ```bash
    kubectl create clusterrolebinding "cluster-admin-$(whoami)" \
      --clusterrole=cluster-admin \
      --user="$(gcloud config get-value core/account)"
    ```

2. Sur un cluster GKE privé, ouvrez le port `8443/tcp` dans le pare-feu VPC.
   Autorisez ce flux depuis les nœuds maîtres vers les nœuds worker.

    **NOTE :** Ouvrez `8443/tcp` en complément des ports `443/tcp` et
    `10250/tcp` requis par GKE privé pour les webhooks d'admission KubeDB.

### Appliquer un RBAC personnalisé à une base MySQL

1. Créez l'espace de noms `demo` et le `ServiceAccount`
   `my-custom-serviceaccount` :

    ```bash
    kubectl create ns demo
    kubectl create serviceaccount -n demo my-custom-serviceaccount
    ```

2. Enregistrez `my-custom-role.yaml` et appliquez le `Role` minimal :

    ```yaml
    apiVersion: rbac.authorization.k8s.io/v1
    kind: Role
    metadata:
      name: my-custom-role
      namespace: demo
    rules:
      - apiGroups:
          - policy
        resourceNames:
          - mysql-db
        resources:
          - podsecuritypolicies
        verbs:
          - use
    ```

    ```bash
    kubectl apply -f my-custom-role.yaml
    ```

3. Créez le `RoleBinding` pour associer `my-custom-role` à
   `my-custom-serviceaccount` :

    ```bash
    kubectl create rolebinding my-custom-rolebinding \
      --role=my-custom-role \
      --serviceaccount=demo:my-custom-serviceaccount \
      --namespace=demo
    ```

4. Déployez l'instance `MySQL` `quick-mysql` (`9.7.1`) avec
   `serviceAccountName: my-custom-serviceaccount` :

    ```yaml
    apiVersion: kubedb.com/v1
    kind: MySQL
    metadata:
      name: quick-mysql
      namespace: demo
    spec:
      version: "9.7.1"
      storageType: Durable
      podTemplate:
        spec:
          serviceAccountName: my-custom-serviceaccount
      storage:
        storageClassName: "standard"
        accessModes:
          - ReadWriteOnce
        resources:
          requests:
            storage: 1Gi
      deletionPolicy: DoNotTerminate
    ```

    ```bash
    kubectl apply -f my-custom-db.yaml
    ```

    **NOTE :** Si `serviceAccountName` est vide ou absent, KubeDB crée
    automatiquement le `ServiceAccount`, le `Role` et le `RoleBinding`.

5. Pour partager ce compte sur une deuxième instance `minute-mysql`, réutilisez
   `serviceAccountName: my-custom-serviceaccount` dans son manifeste `MySQL`.

### Accorder la capacité SYS_NICE contre l'erreur mbind

1. Examinez les journaux du pod MySQL pour détecter le message
   `mbind: Operation not permitted` :

    ```bash
    kubectl logs -n demo quick-mysql-0 | grep -i "mbind"
    ```

2. Si ce message apparaît, ajoutez le bloc `securityContext.capabilities` au
   conteneur `mysql` dans `spec.podTemplate.spec.containers` :

    ```yaml
    apiVersion: kubedb.com/v1
    kind: MySQL
    metadata:
      name: quick-mysql-sys-nice
      namespace: demo
    spec:
      version: "9.7.1"
      storageType: Durable
      podTemplate:
        spec:
          serviceAccountName: my-custom-serviceaccount
          containers:
            - name: mysql
              securityContext:
                capabilities:
                  add:
                    - SYS_NICE
                  drop:
                    - ALL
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
    kubectl apply -f mysql-sys-nice.yaml
    ```

## Vérification

1. Vérifiez la création des politiques réseau dans `kubedb` et `demo` :

    ```bash
    kubectl get networkpolicy -A -l "app.kubernetes.io/managed-by=kubedb.com"
    ```

    **NOTE :** Avec `flavor: cilium`, exécutez
    `kubectl get ciliumnetworkpolicy -A`.

2. Vérifiez les ressources RBAC dans `demo` et l'état `1/1 Running` du pod
   `quick-mysql-0` :

    ```bash
    kubectl get serviceaccount,role,rolebinding -n demo
    kubectl get pod -n demo quick-mysql-0
    ```

3. Consultez les journaux de `quick-mysql-0` et confirmez la ligne
   `/usr/sbin/mysqld: ready for connections.` sans erreur `mbind` :

    ```bash
    kubectl logs -n demo quick-mysql-0 | tail -n 20
    ```

## Retour arrière

1. Pour désactiver les politiques réseau générées, passez
   `global.networkPolicy.enabled=false` avec Helm :

    ```bash
    helm upgrade kubedb oci://ghcr.io/appscode-charts/kubedb \
      --version v2026.11.15 \
      --namespace kubedb \
      --reuse-values \
      --set global.networkPolicy.enabled=false \
      --wait --burst-limit=10000
    ```

2. Supprimez les instances MySQL de test, les ressources RBAC et `demo` :

    ```bash
    kubectl patch -n demo my/quick-mysql \
      -p '{"spec":{"deletionPolicy":"WipeOut"}}' --type="merge"
    kubectl delete -n demo my/quick-mysql my/quick-mysql-sys-nice \
      --ignore-not-found
    kubectl delete -n demo role my-custom-role --ignore-not-found
    kubectl delete -n demo rolebinding my-custom-rolebinding --ignore-not-found
    kubectl delete sa -n demo my-custom-serviceaccount --ignore-not-found
    kubectl delete ns demo
    ```

## Voir aussi

- [Auth et RBAC personnalisé MariaDB](renouveler-auth-et-rbac-personnalise.md)
- [Métriques et sécurité réseau de l'opérateur](../../03-reference/configuration/metriques-et-securite-reseau-operateur.md)
- [Dépannage de l'installation de l'opérateur](../../03-reference/codes-erreurs/depannage-installation-operateur.md)
