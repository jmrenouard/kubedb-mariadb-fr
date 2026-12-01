# Documentation KubeDB MariaDB (v2026.11.15)

Documentation technique francophone pour déployer, exploiter et superviser
MariaDB sur Kubernetes avec KubeDB `v2026.11.15`.

## Portail documentaire

Accédez directement au [portail principal](docs/index.md) ou sélectionnez la
section adaptée à votre objectif :

| Section | Usage | Accès |
| :--- | :--- | :--- |
| **Tutoriels** | Découvrir KubeDB MariaDB en bac à sable local | [docs/01-tutoriels](docs/01-tutoriels/index.md) |
| **Guides pratiques** | Exécuter une procédure ou un runbook d'astreinte | [docs/02-guides-pratiques](docs/02-guides-pratiques/index.md) |
| **Référence** | Consulter les CRD, paramètres, ports et CLI | [docs/03-reference](docs/03-reference/index.md) |
| **Explications** | Comprendre l'architecture, les ADR et les flux | [docs/04-explications](docs/04-explications/index.md) |

## Nouveautés couvertes dans v2026.11.15

- **Catalogue MariaDB `12.3.2` :** 15 versions prises en charge, avec épinglage
  LTS **`11.8.5`** pour la topologie `MariaDBReplication` et MaxScale.
- **Branchement de bases (KubeDB Courier) :** ressource `Branch`
  (`courier.kubedb.com/v1alpha1`) sur instantanés CSI Ceph RBD, clonage même
  cluster ou multi-cluster OCM, rafraîchissement planifié, réinitialisation du
  mot de passe root et post-actions d'anonymisation PII.
- **Supervision Grafana et Panopticon :** déploiement `kube-prometheus-stack`,
  `appscode/panopticon` (`v2026.4.30`), `appscode/grafana-operator`
  (`v2026.6.12`) et 4 tableaux de bord MariaDB dédiés.
- **Autoscaling du stockage intégré :** serveur interne
  `kubedb-autoscaler.storage-metrics-server.enabled=true` exposant
  `custom.metrics.k8s.io` sans Prometheus externe requis.
- **Reconfiguration maîtrisée :** contrôle `spec.configuration.restart`
  (`auto`, `"false"`, `"true"`) et gestion du redémarrage sur
  `removeCustomConfig: true`.

## Prévisualisation et validation locale

Installez les dépendances MkDocs et lancez le serveur local :

```bash
pip install mkdocs-material mike pytest pyyaml
mkdocs serve
```

Exécutez la chaîne de vérification complète avant toute contribution :

```bash
mkdocs build --strict
npx --yes markdownlint-cli2 "docs/**/*.md" "README.md"
pytest -v
```
