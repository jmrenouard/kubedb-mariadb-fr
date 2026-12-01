# Configurer le chiffrement de transport TLS/SSL sur MariaDB

Cette procédure configure un `Issuer` `cert-manager` et déploie MariaDB `12.3.2`
autonome ou en cluster avec chiffrement TLS/SSL et `requireSSL: true`.

## Prérequis

- Disposez d'un cluster Kubernetes accessible avec `kubectl`.
- Installez `cert-manager` version `v1.0.0` ou supérieure dans le cluster.
- Installez l'opérateur KubeDB `v2026.11.15` dans le cluster.
- Installez `openssl` sur votre poste de travail.
- Vérifiez la disponibilité de la `StorageClass` nommée `standard`.

## Consignes de sécurité

**ATTENTION :** Protégez la clé privée de l'autorité de certification `ca.key`.
Toute fuite de `ca.key` compromet les certificats TLS de toutes les bases liées
à cet `Issuer`.

**ATTENTION :** Activez `spec.requireSSL: true` pour refuser les connexions en
clair.
Sans cette option, les clients peuvent se connecter sans chiffrement.

## Étapes

### Créer l'autorité de certification et l'Issuer cert-manager

1. Créez l'espace de noms isolé `demo` :

    ```bash
    kubectl create ns demo
    ```

2. Générez le certificat CA et sa clé privée avec `openssl` :

    ```bash
    openssl req -x509 -nodes -days 365 -newkey rsa:2048 \
      -keyout ./ca.key -out ./ca.crt -subj "/CN=mariadb/O=kubedb"
    ```

3. Créez le Secret TLS `md-ca` dans l'espace de noms `demo` :

    ```bash
    kubectl create secret tls md-ca \
      --cert=ca.crt \
      --key=ca.key \
      --namespace=demo
    ```

4. Enregistrez et appliquez l'`Issuer` `cert-manager` dans `issuer.yaml` :

    ```yaml
    apiVersion: cert-manager.io/v1
    kind: Issuer
    metadata:
      name: md-issuer
      namespace: demo
    spec:
      ca:
        secretName: md-ca
    ```

    ```bash
    kubectl apply -f issuer.yaml
    ```

### Déployer MariaDB autonome avec TLS/SSL

1. Enregistrez le manifeste dans `tls-standalone.yaml` :

    ```yaml
    apiVersion: kubedb.com/v1
    kind: MariaDB
    metadata:
      name: md-standalone-tls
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
      requireSSL: true
      tls:
        issuerRef:
          apiGroup: cert-manager.io
          kind: Issuer
          name: md-issuer
        certificates:
          - alias: server
            subject:
              organizations:
                - kubedb:server
            dnsNames:
              - localhost
            ipAddresses:
              - "127.0.0.1"
      deletionPolicy: WipeOut
    ```

2. Appliquez `tls-standalone.yaml` et attendez la phase `Ready` :

    ```bash
    kubectl apply -f tls-standalone.yaml
    kubectl get mariadb,petset -n demo md-standalone-tls
    ```

### Déployer un cluster MariaDB 3 nœuds avec TLS/SSL

1. Enregistrez le manifeste du cluster dans `tls-cluster.yaml` :

    ```yaml
    apiVersion: kubedb.com/v1
    kind: MariaDB
    metadata:
      name: md-cluster-tls
      namespace: demo
    spec:
      version: "12.3.2"
      replicas: 3
      storageType: Durable
      storage:
        storageClassName: "standard"
        accessModes:
          - ReadWriteOnce
        resources:
          requests:
            storage: 1Gi
      requireSSL: true
      tls:
        issuerRef:
          apiGroup: cert-manager.io
          kind: Issuer
          name: md-issuer
        certificates:
          - alias: server
            subject:
              organizations:
                - kubedb:server
            dnsNames:
              - localhost
            ipAddresses:
              - "127.0.0.1"
      deletionPolicy: WipeOut
    ```

2. Appliquez `tls-cluster.yaml` et attendez que les trois pods atteignent
   `1/1 Running` :

    ```bash
    kubectl apply -f tls-cluster.yaml
    kubectl get mariadb -n demo md-cluster-tls
    kubectl get pod -n demo | grep md-cluster-tls
    ```

**NOTE :** KubeDB crée automatiquement les secrets TLS sous la forme
`<nom-mariadb>-<alias>-cert` (`server`, `archiver` et `metrics-exporter`).

## Vérification

### Vérifier les secrets et fichiers de certificats

1. Listez les secrets TLS créés dans `demo` :

    ```bash
    kubectl get secrets -n demo | grep md-standalone-tls
    kubectl get secrets -n demo | grep md-cluster-tls
    ```

2. Vérifiez la présence des fichiers `ca.crt`, `tls.crt` et `tls.key` dans
   `/etc/mysql/certs/client` et `/etc/mysql/certs/server` :

    ```bash
    kubectl exec -it -n demo md-cluster-tls-0 -- ls /etc/mysql/certs/client
    kubectl exec -it -n demo md-cluster-tls-0 -- ls /etc/mysql/certs/server
    ```

### Vérifier les variables SSL et l'exigence TLS

1. Ouvrez une session MariaDB sur `md-cluster-tls-0` (puis `md-cluster-tls-1`)
   et vérifiez les variables SSL :

    ```bash
    kubectl exec -it -n demo md-cluster-tls-0 -- \
      mariadb -u${MYSQL_ROOT_USERNAME} -p${MYSQL_ROOT_PASSWORD} -e \
      "SHOW VARIABLES LIKE '%ssl%';
       SHOW VARIABLES LIKE '%require_secure_transport%';"
    ```

2. Confirmez `have_ssl = YES` et `require_secure_transport = ON`.

3. Créez un utilisateur avec l'option `REQUIRE SSL` dans MariaDB :

    ```sql
    CREATE USER 'new_user'@'localhost' IDENTIFIED BY '1234' REQUIRE SSL;
    FLUSH PRIVILEGES;
    ```

4. Vérifiez qu'une connexion sans certificat est refusée (`ERROR 1045`) :

    ```bash
    kubectl exec -it -n demo md-cluster-tls-0 -- mariadb -unew_user -p1234
    ```

5. Vérifiez que la connexion réussit avec les certificats TLS :

    ```bash
    kubectl exec -it -n demo md-cluster-tls-0 -- \
      mariadb -unew_user -p1234 \
      --ssl-ca=/etc/mysql/certs/server/ca.crt \
      --ssl-cert=/etc/mysql/certs/server/tls.crt \
      --ssl-key=/etc/mysql/certs/server/tls.key \
      -e "SELECT 1;"
    ```

## Retour arrière

1. Supprimez les ressources `MariaDB` déployées dans `demo` :

    ```bash
    kubectl delete mariadb -n demo md-standalone-tls --ignore-not-found
    kubectl delete mariadb -n demo md-cluster-tls --ignore-not-found
    ```

2. Supprimez l'`Issuer`, le Secret `md-ca` et l'espace de noms `demo` :

    ```bash
    kubectl delete issuer -n demo md-issuer --ignore-not-found
    kubectl delete secret -n demo md-ca --ignore-not-found
    kubectl delete ns demo
    ```

3. Supprimez les fichiers locaux `ca.key` et `ca.crt` après le test.

## Sections associées

- [Renouveler ou supprimer TLS](reconfigurer-et-renouveler-tls.md)
- [Spécification MariaDB et AppBinding](../../03-reference/configuration/specification-mariadb-et-appbinding.md)
- [Cycle de vie MariaDB dans KubeDB](../../04-explications/vue-architecture/cycle-de-vie-kubedb-mariadb.md)
