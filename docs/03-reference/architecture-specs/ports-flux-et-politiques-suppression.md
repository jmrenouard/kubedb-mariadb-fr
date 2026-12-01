# Référence des ports réseau, flux et politiques de suppression

Spécifications des ports TCP/UDP, des services Kubernetes créés par KubeDB, des
politiques de suppression (`MariaDB` et `Branch`) et des ressources par défaut.

## 1. Matrice des ports réseau et flux

| Composant source | Composant destination | Protocole | Port | Service / Usage |
| :--- | :--- | :--- | :--- | :--- |
| Applications clientes | Pods MariaDB / Service principal | TCP | `3306` | Connexions SQL (`<name>` et `<name>-standby`). |
| Applications clientes | Proxy MaxScale | TCP | `3306` | Routage lecture/écriture (`<name>-mx`). |
| Administrateur / navigateur | MaxScale REST API et GUI | TCP | `8989` | Interface web et API MaxScale (`enableUI: true`). |
| Nœuds Galera | Pairs Galera | TCP / UDP | `4567` | Communication de groupe et réplication `wsrep`. |
| Nœuds Galera | Pairs Galera | TCP | `4568` | Transfert d'état incrémental (IST). |
| Nœuds Galera | Pairs Galera | TCP | `4444` | Transfert d'état complet (SST). |
| Serveur Prometheus | Exportateur MariaDB (stats) | TCP | `9104` ou `56790` | Collecte `/metrics` sur `<name>-stats` (selon version et `exporter.port`). |
| Serveur Prometheus / navigateur | Prometheus | TCP | `9090` | Interface web, API PromQL et cibles de collecte. |
| Navigateur / `grafana-operator` | Grafana | TCP | `3000` (Service `80`) | Interface web et API `/api/auth/keys`. |
| Pods PITR (NFS) | Serveur NFS | TCP | `2049`, `20048`, `111` | Partage NFS (`nfs`, `mountd`, `rpcbind`). |

## 2. Services Kubernetes créés par l'opérateur

| Modèle de nom | Type par défaut | Ports | Présence | Rôle |
| :--- | :--- | :--- | :--- | :--- |
| `<name>` | `ClusterIP` | `3306/TCP` | Toutes topologies | Point d'accès principal (ou maître en réplication). |
| `<name>-pods` | `ClusterIP` (`None`) | `3306/TCP` | Toutes topologies | Service headless directeur du `PetSet` MariaDB. |
| `<name>-standby` | `ClusterIP` | `3306/TCP` | `MariaDBReplication` | Point d'accès lecture vers les réplicas secondaires. |
| `<name>-mx` | `ClusterIP` | `3306/TCP`, `8989/TCP` | `MariaDBReplication` | Proxy SQL MaxScale et interface web REST/GUI. |
| `<name>-mx-pods` | `ClusterIP` (`None`) | `3306/TCP` | `MariaDBReplication` | Service headless directeur du `PetSet` MaxScale. |
| `<name>-stats` | `ClusterIP` | `9104/TCP` ou `56790/TCP` | Si `spec.monitor` actif | Point de collecte Prometheus (`kubedb.com/role=stats`). |

## 3. Politiques de suppression MariaDB (`spec.deletionPolicy`)

La valeur par défaut est `Delete`. Définir `spec.halted: true` conserve la
ressource `MariaDB`, ses PVC et ses secrets tout en positionnant la politique
sur `Halt`.

| Action lors de `kubectl delete mariadb` | `DoNotTerminate` | `Halt` | `Delete` (défaut) | `WipeOut` |
| :--- | :--- | :--- | :--- | :--- |
| Rejet par le webhook de validation | Oui | Non | Non | Non |
| Suppression du `PetSet` et des pods | Non | Oui | Oui | Oui |
| Suppression des Services | Non | Oui | Oui | Oui |
| Suppression des PVC | Non | Non | Oui | Oui |
| Suppression des Secrets d'authentification | Non | Non | Non | Oui |
| Suppression des instantanés associés | Non | Non | Non | Oui |

## 4. Politiques de suppression Branch (`spec.deletionPolicy`)

Les deux politiques de `courier.kubedb.com/v1alpha1` `Branch` conservent la
base source et l'espace de noms cible. Le nettoyage s'exécute via finaliseurs.

| Politique | Valeur par défaut | Base cible et PVC clonés | Secrets et Jobs d'action | Instantanés de branche |
| :--- | :--- | :--- | :--- | :--- |
| `Delete` | Oui | Supprimés | Supprimés | Supprimés |
| `Orphan` | Non | Conservés indépendamment | Secrets conservés, Jobs et suivi Courier supprimés | Nettoyés selon dépendances CSI |

## 5. Ressources et contextes de sécurité par défaut

Valeurs par défaut appliquées par l'opérateur sur les conteneurs MariaDB et
MaxScale (`runAsNonRoot: true`, `allowPrivilegeEscalation: false`,
`seccompProfile.type: RuntimeDefault`, `capabilities.drop: [ALL]`) :

| Conteneur | `requests.cpu` | `requests.memory` | `limits.memory` | `runAsUser` / `fsGroup` | Volume par défaut (exemples) |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `mariadb` | `500m` | `1Gi` | `1Gi` | `999` / `999` | `1Gi` (autonome/Galera), `2Gi` (Branch), `10Gi` (PITR) |
| `md-coordinator` | `200m` | `256Mi` | `256Mi` | `999` / `999` | Aucun |
| `mariadb-init` | `200m` | `256Mi` | `512Mi` | `999` / `999` | Aucun |
| `maxscale` | `200m` | `256Mi` | `512Mi` | `997` (ou `995`) / `997` | `50Mi` |
| `maxscale-init` | `200m` | `256Mi` | `512Mi` | `997` / `997` | Aucun |

## Sections associées

| Thème | Page |
| :--- | :--- |
| Configurer le chiffrement de transport | [Configurer le chiffrement TLS/SSL](../../02-guides-pratiques/securite/configurer-chiffrement-tls.md) |
| Consulter les options de branchement | [Spécification de la CRD Branch](../configuration/specification-crd-branch.md) |
| Étudier les architectures de clustering | [Topologies de clustering et déploiement](../../04-explications/vue-architecture/topologies-clustering-et-distribue.md) |
