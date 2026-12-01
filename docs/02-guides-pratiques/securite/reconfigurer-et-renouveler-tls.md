# Ajouter, renouveler, modifier ou supprimer les certificats TLS MariaDB

Cette procédure ajoute, renouvelle, met à jour et supprime les certificats TLS
d'un cluster MariaDB `12.3.2` avec `MariaDBOpsRequest` (`ReconfigureTLS`).

## Prérequis

- Disposez d'un cluster Kubernetes accessible avec `kubectl`.
- Installez `cert-manager` version `v1.6.0` ou supérieure dans le cluster.
- Installez l'opérateur KubeDB `v2026.11.15` dans le cluster.
- Installez `openssl` sur votre poste de travail.
- Vérifiez la présence d'un cluster MariaDB `12.3.2` nommé `sample-mariadb`
  dans l'espace de noms `demo`.

## Consignes de sécurité

**ATTENTION :** Planifiez une fenêtre de maintenance avant d'activer ou de
modifier TLS avec `requireSSL: true`.
La base subit une coupure temporaire pendant que `MariaDBOpsRequest` reste en
phase `Progressing`.

**ATTENTION :** Ne supprimez jamais TLS (`remove: true`) sur un cluster de
production exposé à des clients non fiables.
La désactivation de TLS expose le trafic SQL en clair.

## Étapes

### Déployer une base sans TLS et un Issuer (si absents)

1. Si aucun cluster n'existe, créez `demo` et déployez `sample-mariadb.yaml` :

    ```bash
    kubectl create ns demo
    ```

    ```yaml
    apiVersion: kubedb.com/v1
    kind: MariaDB
    metadata:
      name: sample-mariadb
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
      deletionPolicy: WipeOut
    ```

    ```bash
    kubectl create -f sample-mariadb.yaml
    kubectl get mariadb -n demo
    ```

2. Générez le certificat CA, créez le Secret `md-ca` et appliquez
   `issuer.yaml` :

    ```bash
    openssl req -x509 -nodes -days 365 -newkey rsa:2048 \
      -keyout ./ca.key -out ./ca.crt -subj "/CN=mariadb/O=kubedb"
    kubectl create secret tls md-ca --cert=ca.crt --key=ca.key -n demo
    ```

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

**NOTE :** Les étapes `ReconfigureTLS` sont identiques pour MariaDB autonome et
pour un cluster MariaDB.

### Ajouter TLS à un cluster existant

1. Enregistrez et appliquez `mdops-add-tls.yaml` :

    ```yaml
    apiVersion: ops.kubedb.com/v1alpha1
    kind: MariaDBOpsRequest
    metadata:
      name: mdops-add-tls
      namespace: demo
    spec:
      type: ReconfigureTLS
      databaseRef:
        name: sample-mariadb
      tls:
        requireSSL: true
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
    ```

    ```bash
    kubectl apply -f mdops-add-tls.yaml
    kubectl get mariadbopsrequest -n demo
    ```

2. Attendez que `mdops-add-tls` affiche le statut `Successful`.

### Renouveler les certificats TLS (rotation)

1. Relevez la date d'expiration actuelle du certificat dans `sample-mariadb-0` :

    ```bash
    kubectl exec -it -n demo sample-mariadb-0 -c mariadb -- bash
    apt update && apt install -y openssl
    openssl x509 -in /etc/mysql/certs/client/tls.crt \
      -inform PEM -enddate -nameopt RFC2253 -noout
    ```

2. Enregistrez et appliquez `mdops-rotate-tls.yaml` :

    ```yaml
    apiVersion: ops.kubedb.com/v1alpha1
    kind: MariaDBOpsRequest
    metadata:
      name: mdops-rotate-tls
      namespace: demo
    spec:
      type: ReconfigureTLS
      databaseRef:
        name: sample-mariadb
      tls:
        rotateCertificates: true
    ```

    ```bash
    kubectl apply -f mdops-rotate-tls.yaml
    kubectl get mariadbopsrequest -n demo
    ```

3. Attendez que `mdops-rotate-tls` affiche `Successful`.

### Modifier les attributs ou l'émetteur d'un certificat

1. Examinez le certificat serveur actuel avec `kubectl describe` :

    ```bash
    kubectl describe certificate -n demo sample-mariadb-server-cert
    ```

2. Enregistrez et appliquez `mdops-update-tls.yaml` pour ajouter
   `emailAddresses` (ou changer `issuerRef`) :

    ```yaml
    apiVersion: ops.kubedb.com/v1alpha1
    kind: MariaDBOpsRequest
    metadata:
      name: mdops-update-tls
      namespace: demo
    spec:
      type: ReconfigureTLS
      databaseRef:
        name: sample-mariadb
      tls:
        certificates:
          - alias: server
            subject:
              organizations:
                - kubedb:server
            emailAddresses:
              - "kubedb@appscode.com"
    ```

    ```bash
    kubectl apply -f mdops-update-tls.yaml
    kubectl get mariadbopsrequest -n demo
    ```

**NOTE :** Le champ `spec.tls.certificates[].alias` accepte `server`, `client`
et `metrics-exporter`.

### Supprimer TLS du cluster

1. Enregistrez et appliquez `mdops-remove-tls.yaml` :

    ```yaml
    apiVersion: ops.kubedb.com/v1alpha1
    kind: MariaDBOpsRequest
    metadata:
      name: mdops-remove-tls
      namespace: demo
    spec:
      type: ReconfigureTLS
      databaseRef:
        name: sample-mariadb
      tls:
        remove: true
    ```

    ```bash
    kubectl apply -f mdops-remove-tls.yaml
    kubectl get mariadbopsrequest -n demo
    ```

## Vérification

1. Après ajout de TLS, vérifiez `have_ssl = YES` et
   `require_secure_transport = ON` :

    ```bash
    kubectl exec -it -n demo sample-mariadb-0 -c mariadb -- \
      mariadb -u${MYSQL_ROOT_USERNAME} -p${MYSQL_ROOT_PASSWORD} -e \
      "SHOW VARIABLES LIKE '%ssl%';
       SHOW VARIABLES LIKE '%require_secure_transport%';"
    ```

2. Après rotation, vérifiez que `notAfter` a progressé :

    ```bash
    kubectl exec -it -n demo sample-mariadb-0 -c mariadb -- \
      openssl x509 -in /etc/mysql/certs/client/tls.crt \
      -inform PEM -enddate -nameopt RFC2253 -noout
    ```

3. Après mise à jour, vérifiez le sujet et l'adresse courriel du certificat :

    ```bash
    kubectl exec -it -n demo sample-mariadb-0 -c mariadb -- \
      openssl x509 -in /etc/mysql/certs/server/tls.crt \
      -inform PEM -subject -email -nameopt RFC2253 -noout
    ```

4. Après suppression de TLS, confirmez que `have_ssl` affiche `DISABLED`.

## Retour arrière

1. Si un nouvel `Issuer` ou certificat bloque les clients, appliquez un nouveau
   `MariaDBOpsRequest` `ReconfigureTLS` avec l'`issuerRef` précédent.

2. En cas d'échec lors de l'activation TLS, appliquez `mdops-remove-tls.yaml`
   pour revenir temporairement en mode sans TLS.

3. Pour nettoyer l'environnement de test :

    ```bash
    kubectl delete mariadb -n demo --all
    kubectl delete issuer -n demo --all
    kubectl delete mariadbopsrequest -n demo --all
    kubectl delete ns demo
    ```

## Sections associées

- [Spécification OpsRequest et Autoscaler](../../03-reference/configuration/specification-opsrequest-et-autoscaler.md)
- [Réconciliation des opérations Day-2 OpsRequest](../../04-explications/analyses-internes/reconciliation-day2-opsrequest.md)
