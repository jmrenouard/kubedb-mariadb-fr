# Renouveler les secrets d'authentification MariaDB et appliquer un RBAC personnalisé

Cette procédure renouvelle les secrets d'authentification MariaDB `12.3.2` avec
`RotateAuth` et configure un `ServiceAccount`, un `Role` et un `RoleBinding`
personnalisés.

## Prérequis

- Disposez d'un cluster Kubernetes accessible avec `kubectl` et `jq`.
- Installez l'opérateur KubeDB `v2026.11.15` et KubeDB Ops-Manager.
- Vérifiez la disponibilité de la `StorageClass` nommée `standard`.
- Disposez des droits cluster pour créer des `ServiceAccount`, `Role`,
  `RoleBinding` et `MariaDBOpsRequest`.

## Consignes de sécurité

**ATTENTION :** Ne modifiez pas la clé `username` lors d'une rotation
`RotateAuth` avec un Secret utilisateur.
KubeDB autorise uniquement le changement de `password` pour le compte `root`
existant.

**ATTENTION :** Accordez uniquement les droits minimaux au `Role` lié au
`ServiceAccount` personnalisé.
Lorsque le `ServiceAccount` existe déjà, KubeDB ne gère pas ses droits RBAC.

## Étapes

### Préparer l'espace de noms et la base MariaDB

1. Créez l'espace de noms `demo` :

    ```bash
    kubectl create ns demo
    ```

2. Déployez `sample-mariadb.yaml` en version `12.3.2` et attendez `Ready` :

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
    kubectl get mariadb -n demo -w
    ```

3. Relevez le Secret d'authentification initial et ses identifiants :

    ```bash
    kubectl get mariadb -n demo sample-mariadb -o json | jq .spec.authSecret.name
    kubectl get secret -n demo sample-mariadb-auth \
      -o=jsonpath='{.data.username}' | base64 -d
    kubectl get secret -n demo sample-mariadb-auth \
      -o=jsonpath='{.data.password}' | base64 -d
    ```

### Renouveler le mot de passe avec génération automatique

1. Enregistrez et appliquez `mdops-rotate-auth-generated.yaml` :

    ```yaml
    apiVersion: ops.kubedb.com/v1alpha1
    kind: MariaDBOpsRequest
    metadata:
      name: mdops-rotate-auth-generated
      namespace: demo
    spec:
      type: RotateAuth
      databaseRef:
        name: sample-mariadb
      timeout: 5m
      apply: IfReady
    ```

    ```bash
    kubectl apply -f mdops-rotate-auth-generated.yaml
    kubectl get mariadbopsrequest -n demo
    ```

2. Attendez que `mdops-rotate-auth-generated` atteigne la phase `Successful`.

**NOTE :** KubeDB enregistre l'ancien identifiant dans `username.prev` et
`password.prev` du Secret pour faciliter le retour arrière.

### Renouveler le mot de passe avec un Secret personnalisé

1. Créez le Secret `sample-mariadb-auth-user` de type
   `kubernetes.io/basic-auth` :

    ```bash
    kubectl create secret generic sample-mariadb-auth-user -n demo \
      --type=kubernetes.io/basic-auth \
      --from-literal=username=root \
      --from-literal=password=testpassword
    ```

2. Enregistrez et appliquez `mdops-rotate-auth-user.yaml` :

    ```yaml
    apiVersion: ops.kubedb.com/v1alpha1
    kind: MariaDBOpsRequest
    metadata:
      name: mdops-rotate-auth-user
      namespace: demo
    spec:
      type: RotateAuth
      databaseRef:
        name: sample-mariadb
      authentication:
        secretRef:
          kind: Secret
          name: sample-mariadb-auth-user
      timeout: 5m
      apply: IfReady
    ```

    ```bash
    kubectl apply -f mdops-rotate-auth-user.yaml
    kubectl get mariadbopsrequest -n demo
    ```

3. Attendez que `mdops-rotate-auth-user` atteigne `Successful`.

### Appliquer des ressources RBAC personnalisées à moindre privilège

1. Créez le `ServiceAccount` `md-custom-serviceaccount` dans `demo` :

    ```bash
    kubectl create serviceaccount -n demo md-custom-serviceaccount
    ```

2. Enregistrez et appliquez le `Role` `md-custom-role.yaml` :

    ```yaml
    apiVersion: rbac.authorization.k8s.io/v1
    kind: Role
    metadata:
      name: md-custom-role
      namespace: demo
    rules:
      - apiGroups:
          - policy
        resourceNames:
          - maria-db
        resources:
          - podsecuritypolicies
        verbs:
          - use
    ```

    ```bash
    kubectl apply -f md-custom-role.yaml
    ```

3. Liez `md-custom-role` à `md-custom-serviceaccount` avec un `RoleBinding` :

    ```bash
    kubectl create rolebinding md-custom-rolebinding \
      --role=md-custom-role \
      --serviceaccount=demo:md-custom-serviceaccount \
      --namespace=demo
    ```

4. Déployez MariaDB avec `spec.podTemplate.spec.serviceAccountName` dans
   `md-custom-db.yaml` :

    ```yaml
    apiVersion: kubedb.com/v1
    kind: MariaDB
    metadata:
      name: sample-mariadb-rbac
      namespace: demo
    spec:
      version: "12.3.2"
      storageType: Durable
      podTemplate:
        spec:
          serviceAccountName: md-custom-serviceaccount
      storage:
        storageClassName: "standard"
        accessModes:
          - ReadWriteOnce
        resources:
          requests:
            storage: 1Gi
      deletionPolicy: WipeOut
    ```

    ```bash
    kubectl apply -f md-custom-db.yaml
    ```

5. Réutilisez le même `ServiceAccount` sur une seconde instance
   `another-mariadb` avec `serviceAccountName: md-custom-serviceaccount`.

**NOTE :** Si `serviceAccountName` est vide ou absent, KubeDB crée le
`ServiceAccount`, le `Role` et le `RoleBinding` automatiquement.

## Vérification

### Vérifier la rotation d'authentification

1. Vérifiez le Secret actif et les clés de retour arrière `.prev` :

    ```bash
    kubectl get mariadb -n demo sample-mariadb -o json | jq .spec.authSecret.name
    kubectl get secret -n demo sample-mariadb-auth-user \
      -o=jsonpath='{.data.password}' | base64 -d
    kubectl get secret -n demo sample-mariadb-auth-user \
      -o go-template='{{ index .data "password.prev" }}' | base64 -d
    ```

2. Connectez-vous à `sample-mariadb-0` avec le nouveau mot de passe :

    ```bash
    kubectl exec -it -n demo sample-mariadb-0 -- \
      mariadb -u root --password='testpassword' -e "SHOW DATABASES;"
    ```

3. Examinez les événements du `MariaDBOpsRequest` pour confirmer
   `UpdateCredential` et `RotateAuth` :

    ```bash
    kubectl describe mariadbopsrequest -n demo mdops-rotate-auth-user
    ```

### Vérifier le RBAC personnalisé

1. Vérifiez la présence des trois ressources RBAC dans `demo` :

    ```bash
    kubectl get serviceaccount,role,rolebindings -n demo
    ```

2. Vérifiez que les pods `sample-mariadb-rbac-0` et `another-mariadb-0` sont à
   `1/1 Running` et affichent `mysqld: ready for connections.` :

    ```bash
    kubectl get pod -n demo sample-mariadb-rbac-0 another-mariadb-0
    kubectl logs -n demo sample-mariadb-rbac-0 | tail -n 10
    ```

## Retour arrière

1. Pour revenir au mot de passe précédent, lisez `password.prev` dans le Secret
   d'authentification.

2. Créez un Secret `kubernetes.io/basic-auth` avec cette ancienne valeur puis
   appliquez un nouveau `MariaDBOpsRequest` `RotateAuth`.

3. Pour nettoyer toutes les ressources de test :

    ```bash
    kubectl delete mariadbopsrequest -n demo \
      mdops-rotate-auth-generated mdops-rotate-auth-user --ignore-not-found
    kubectl delete mariadb -n demo sample-mariadb sample-mariadb-rbac \
      another-mariadb --ignore-not-found
    kubectl delete role -n demo md-custom-role --ignore-not-found
    kubectl delete rolebinding -n demo md-custom-rolebinding --ignore-not-found
    kubectl delete sa -n demo md-custom-serviceaccount --ignore-not-found
    kubectl delete secret -n demo sample-mariadb-auth-user sample-mariadb-auth \
      --ignore-not-found
    kubectl delete ns demo
    ```

## Sections associées

- [Spécification OpsRequest et Autoscaler](../../03-reference/configuration/specification-opsrequest-et-autoscaler.md)
- [Cycle de vie MariaDB dans KubeDB](../../04-explications/vue-architecture/cycle-de-vie-kubedb-mariadb.md)
