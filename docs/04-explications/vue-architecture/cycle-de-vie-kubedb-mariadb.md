# Cycle de vie de l'opérateur KubeDB MariaDB et architecture de sécurité

KubeDB gère MariaDB de manière déclarative sur Kubernetes via la ressource
personnalisée `MariaDB` (`kubedb.com/v1`). L'opérateur observe cette
spécification et maintient l'état réel du cluster en cohérence.

## Plan de contrôle et réconciliation

L'opérateur KubeDB sépare le provisionnement initial et la gestion Day-2
entre deux contrôleurs spécialisés. Le Provisioner déploie les ressources
de base tandis que l'Ops-Manager orchestre les certificats et mutations.

![Cycle de vie MariaDB](../../assets/architecture/mariadb-lifecycle.png)

Lorsqu'un objet `MariaDB` est créé, le contrôleur résout la ressource
`MariaDBVersion` référencée par `spec.version`. Le catalogue `v2026.11.15`
propose 15 versions jusqu'à `12.3.2` (`mariadb:12.3.2-noble`).

```mermaid
flowchart LR
    User["Objet MariaDB (kubedb.com/v1)"]
    Webhook["Webhook (mariadb.validators.kubedb.com)"]
    Prov["Provisioner KubeDB"]
    Ops["Ops-Manager KubeDB"]
    CM["cert-manager (Issuer et Certificate)"]
    Pet["PetSet et PVC"]
    Svc["Services (principal et pods)"]
    Auth["Secret d'authentification"]
    Bind["AppBinding"]

    User --> Webhook
    Webhook --> Prov
    Prov --> Auth
    Prov --> Svc
    Prov --> Bind
    User --> Ops
    Ops --> CM
    CM -->|"Secrets TLS"| Prov
    Prov --> Pet
```

![Plan de contrôle et réconciliation diagram 1](../../assets/diagrams/04-explications-vue-architecture-cycle-de-vie-kubedb-mariadb-d1.png)

## Propriété des ressources Kubernetes

Pour chaque base `MariaDB`, le Provisioner crée et possède un ensemble
cohérent d'objets Kubernetes. Le webhook de validation bloque toute
modification illégale des champs immuables.

- **Charge de travail :** un `PetSet` orchestre les pods MariaDB selon
  `spec.podTemplate`, `podPlacementPolicy` et les limites de ressources.
- **Exposition réseau :** un Service principal porte le nom de l'objet et
  un Service headless `<nom>-pods` assure l'adressage individuel.
- **Découverte applicative :** un objet `AppBinding` expose l'endpoint,
  le port, le Secret d'accès et la configuration TLS aux consommateurs.
- **Identité et RBAC :** si `serviceAccountName` reste vide ou inexistant,
  KubeDB génère le `ServiceAccount`, le `Role` et le `RoleBinding`.

Lorsque le `ServiceAccount` existe déjà avant le déploiement, l'opérateur
l'utilise tel quel sans le modifier. L'administrateur conserve alors la
responsabilité de ses autorisations RBAC.

Le webhook `mariadb.validators.kubedb.com` interdit les variables
`MYSQL_ROOT_PASSWORD`, `MYSQL_ALLOW_EMPTY_PASSWORD`,
`MYSQL_RANDOM_ROOT_PASSWORD` et `MYSQL_ONETIME_PASSWORD` dans `spec.env`.

Les champs `spec.authSecret`, `spec.init`, `spec.storageType`,
`spec.storage`, `nodeSelector` et `env` restent immuables après création.
Toute modification directe déclenche un rejet du serveur d'API.

## Stockage, mise en pause et politiques de suppression

Le champ `spec.storageType` choisit entre `Durable` (valeur par défaut
reposant sur des PVC dynamiques) et `Ephemeral` (volume `emptyDir`). Les
environnements durables exigent une `StorageClass` dans `spec.storage`.

L'attribut `spec.halted: true` suspend la base en supprimant le `PetSet`
et les Services tout en conservant les PVC et Secrets. KubeDB applique
alors la politique `Halt` par défaut.

| Comportement lors de la suppression | `DoNotTerminate` | `Halt` | `Delete` (défaut) | `WipeOut` |
| :--- | :---: | :---: | :---: | :---: |
| Bloquer la suppression (Webhook) | ✓ | ✗ | ✗ | ✗ |
| Supprimer le `PetSet` | ✗ | ✓ | ✓ | ✓ |
| Supprimer les Services | ✗ | ✓ | ✓ | ✓ |
| Supprimer les PVC | ✗ | ✗ | ✓ | ✓ |
| Supprimer les Secrets gérés | ✗ | ✗ | ✗ | ✓ |
| Supprimer les instantanés | ✗ | ✗ | ✗ | ✓ |

Les Secrets d'authentification fournis directement par l'utilisateur ne
sont ni modifiés ni nettoyés par l'opérateur KubeDB. Cette séparation
protège les identifiants gérés par des coffres externes.

## Chaîne de confiance TLS avec cert-manager

Le chiffrement de transport repose sur `cert-manager` via `spec.requireSSL`
et `spec.tls`. Lorsque `requireSSL` vaut `true`, MariaDB refuse toute
connexion TCP non chiffrée.

![Architecture TLS MariaDB](../../assets/architecture/md-tls-ssl.png)

L'Ops-Manager surveille simultanément l'objet `MariaDB`, l'`Issuer` ou
`ClusterIssuer` référencé par `tls.issuerRef`, les Services et les
Secrets. Il génère ensuite les objets `Certificate` pour chaque alias.

- **`server` :** certifie le serveur MariaDB avec ses noms DNS et IP.
- **`client` :** fournit l'identité cliente pour l'authentification TLS.
- **`archiver` :** sécurise les connexions de l'archiveur PITR.
- **`metrics-exporter` :** chiffre la collecte des métriques du sidecar.

Le contrôleur `cert-manager` signe chaque `Certificate` et crée le Secret
`<base>-<alias>-cert` contenant `ca.crt`, `tls.crt` et `tls.key`. Le
Provisioner attend ces Secrets avant de créer le `PetSet` configuré.

## Mécanisme de rotation d'authentification

La rotation des identifiants root passe par une requête `MariaDBOpsRequest`
de type `RotateAuth`. L'Ops-Manager met en pause la réconciliation du
Provisioner pour éviter tout conflit concurrent.

L'Ops-Manager met à jour le Secret d'authentification `<nom>-auth` ou
bascule vers un nouveau Secret utilisateur. Il redémarre ensuite les pods
MariaDB pour charger les nouvelles variables d'environnement.

Une fois tous les pods prêts avec les nouveaux identifiants, l'Ops-Manager
lève la pause sur l'objet `MariaDB`. Le Provisioner reprend alors sa boucle
de réconciliation normale.

## Sections associées

| Thème | Document |
| :--- | :--- |
| Configuration TLS | [Configurer le chiffrement TLS/SSL](../../02-guides-pratiques/securite/configurer-chiffrement-tls.md) |
| Rotation d'accès et RBAC | [Renouveler les secrets et appliquer un RBAC](../../02-guides-pratiques/securite/renouveler-auth-et-rbac-personnalise.md) |
| Champs CRD complets | [Référence MariaDB, MariaDBVersion et AppBinding](../../03-reference/configuration/specification-mariadb-et-appbinding.md) |
| Modes de clustering | [Topologies de clustering et multi-cluster](topologies-clustering-et-distribue.md) |
