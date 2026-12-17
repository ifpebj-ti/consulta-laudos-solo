# 📜 Changelog

Todas as mudanças notáveis neste projeto serão documentadas neste arquivo.

O formato baseia-se no [Keep a Changelog](https://keepachangelog.com/pt-BR/1.0.0/),
e este projeto adere ao [Semantic Versioning](https://semver.org/lang/pt-BR/).

---

<!--
  As seções a partir da 0.2.9 são geradas pelo release-please ao mergear o PR "chore(main): release X.Y.Z".
  Não edite à mão a versão em andamento. Veja docs/conventions/RELEASES.md.
-->

## [0.2.13](https://github.com/ifpebj-ti/consulta-laudos-solo/compare/consulta-laudos-solo-v0.2.12...consulta-laudos-solo-v0.2.13) (2026-12-17)


### Features

* **backend:** logs estruturados em JSON com request_id, ip e role ([2ed9e78](https://github.com/ifpebj-ti/consulta-laudos-solo/commit/2ed9e78f6f6e48953005ad5388854df953437b2e))


### Bug Fixes

* **backend:** allowlist de dominio institucional e paginacao com offset (FND-20, FND-21) ([1df7b8a](https://github.com/ifpebj-ti/consulta-laudos-solo/commit/1df7b8abe6efd4b1db09e05fdf60a5556d9fd7a1))
* **backend:** bloquear auto-homologacao e auditar escrita cruzada do PowerUser (FND-13, FND-04) ([d00e624](https://github.com/ifpebj-ti/consulta-laudos-solo/commit/d00e62403eac5511cc6d9acfb4b316dc3393dd9c))
* **backend:** contencao de sessao com logout revogavel e token curto para PowerUser (FND-10) ([238ee16](https://github.com/ifpebj-ti/consulta-laudos-solo/commit/238ee165c773b63effb95ac5d655769a4c739f11))
* **backend:** mascarar CPF e remover campos internos da listagem de laudos (FND-07, FND-22) ([c4acbe9](https://github.com/ifpebj-ti/consulta-laudos-solo/commit/c4acbe9a815bac450200f766073ba4499d367d2c))
* **backend:** soft-delete com motivo para desativacao de contas (FND-08) ([d1ac2b3](https://github.com/ifpebj-ti/consulta-laudos-solo/commit/d1ac2b343a858f8b186a873e88372be35448bfab))
* **docker:** atualizar passwd/login e pip para versoes corrigidas (CVE-2026-150246, CVEs do pip) ([76d766b](https://github.com/ifpebj-ti/consulta-laudos-solo/commit/76d766b55394da83521f3ec8f0b2cea5a2e0a56f))
* **docker:** elevar setuptools para versao corrigida (&gt;=83.0) ([2948e42](https://github.com/ifpebj-ti/consulta-laudos-solo/commit/2948e42a892f05ed6d189b332bcbbef01f4f7abe))
* **docker:** force-reinstall setuptools&gt;=84.1 apos COPY e instalar no builder com prefixo ([85b7960](https://github.com/ifpebj-ti/consulta-laudos-solo/commit/85b7960870dc0827b0d4a6fdca04d38030883cf8))
* **docker:** remover dist-info de setuptools 70.x apos COPY do builder ([05db464](https://github.com/ifpebj-ti/consulta-laudos-solo/commit/05db464dee2886233abb98fd935099b53e33579e))
* **docker:** sobrescrever setuptools 70.3.0 da base apos COPY do builder (CVE-2025-47273) ([784f954](https://github.com/ifpebj-ti/consulta-laudos-solo/commit/784f95408b380ed2dacf47a8f015a32e2d518d31))
* **security:** FNDs remanescentes (04, 07, 08, 10, 13, 20, 21, 22) e pendências U2 ([d28db7f](https://github.com/ifpebj-ti/consulta-laudos-solo/commit/d28db7fbd35ee7aad17cc1b0e412db0f211614f5))

## [0.2.12](https://github.com/ifpebj-ti/consulta-laudos-solo/compare/consulta-laudos-solo-v0.2.11...consulta-laudos-solo-v0.2.12) (2026-12-15)


### Features

* **analista:** cadastrar amostras com prazo automatico e integrar fosforo a calibracao ([abd9f15](https://github.com/ifpebj-ti/consulta-laudos-solo/commit/abd9f1570c96ffbf5161e86d8834fd57af41d5d9))
* **auth:** libera acesso total ao poweruser e endurece seguranca ([e12fd38](https://github.com/ifpebj-ti/consulta-laudos-solo/commit/e12fd383db020d978ec2509bb52e011376772dd9))
* **backend/api:** criar rotas de analises e registrar endpoints no app ([7df2f1f](https://github.com/ifpebj-ti/consulta-laudos-solo/commit/7df2f1f5a11f66631047a53f6de7e9f86f2229d6))
* **backend/laudos:** validar recebimento, tipo de análise, cultura e contato da amostra ([3bb5580](https://github.com/ifpebj-ti/consulta-laudos-solo/commit/3bb55808dfa5d7ed7badc0f95e499e9ed05e1602))
* **backend/services:** implementar servicos de calculos agronomicos e gestao de analises ([e8c2eac](https://github.com/ifpebj-ti/consulta-laudos-solo/commit/e8c2eace381228fab76a8fda4cd7ba873f3b4b22))
* **backend:** adiciona campos de analista e metadados ao laudo ([1290183](https://github.com/ifpebj-ti/consulta-laudos-solo/commit/12901837773c7197e1f8d9983e33568bb3d2d2c3))
* **backend:** adiciona configuracoes de ambiente para poweruser ([ccd7e4b](https://github.com/ifpebj-ti/consulta-laudos-solo/commit/ccd7e4b70f52b9215d9cc79ca81f5825b6895422))
* **backend:** adiciona funcoes de hash e verificacao pbkdf2 ([cd078d4](https://github.com/ifpebj-ti/consulta-laudos-solo/commit/cd078d4c7273ef1bb563453a6fece4af4df3076f))
* **backend:** adiciona listagem de laudos e valida roles no router ([1a50caf](https://github.com/ifpebj-ti/consulta-laudos-solo/commit/1a50caf6d6d67c749649203201286cd30e583df8))
* **backend:** adiciona modelo usuario com roles e vinculo auxiliar ([f60c6fc](https://github.com/ifpebj-ti/consulta-laudos-solo/commit/f60c6fc0d269ff2b73dbbe2427127c57673ff159))
* **backend:** adiciona router de gestao de analistas e auxiliares ([b2731d7](https://github.com/ifpebj-ti/consulta-laudos-solo/commit/b2731d7f6551025fb4b40f549cfa8b16e7622d80))
* **backend:** adiciona schemas de login local e gestao de usuarios ([2b738bf](https://github.com/ifpebj-ti/consulta-laudos-solo/commit/2b738bf167f5a019b35279d5e4e9e61f6bc7952d))
* **backend:** adiciona seed de poweruser e analista dev no banco ([bf1954a](https://github.com/ifpebj-ti/consulta-laudos-solo/commit/bf1954a74d69f82220b37b6b7b05db0ded0ab5fe))
* **backend:** aplica escopo de analista e listagem no service ([7fd2de8](https://github.com/ifpebj-ti/consulta-laudos-solo/commit/7fd2de8d5a11b68bd1e878307416483497fea078))
* **backend:** estende schemas de analise com metadados e crea ([6e33639](https://github.com/ifpebj-ti/consulta-laudos-solo/commit/6e33639c8a7390167df4faf15de7aefba25f43ca))
* **backend:** exporta modelo usuario no pacote de models ([6ff9c5c](https://github.com/ifpebj-ti/consulta-laudos-solo/commit/6ff9c5c1f346e760bac73dfb82af2e48f14cf541))
* **backend:** implementa endpoint de login local no router auth ([ff7550e](https://github.com/ifpebj-ti/consulta-laudos-solo/commit/ff7550e14715521fd6eb06cc41839f9d42561f95))
* **backend:** registra router de usuarios na aplicacao fastapi ([cb988aa](https://github.com/ifpebj-ti/consulta-laudos-solo/commit/cb988aa75c1d84c2e736e94ca0c75cbbdfa635f5))
* **backend:** suporta multiplas roles na dependencia require_role ([0a79e10](https://github.com/ifpebj-ti/consulta-laudos-solo/commit/0a79e10979bd31eb873b67e860bd9ad90cb0cbbd))
* **backend:** trilha de auditoria append-only e CORS explicito (FND-09) ([f991627](https://github.com/ifpebj-ti/consulta-laudos-solo/commit/f9916272f7eeab7410e62c047a0a67d8766a4e9d))
* Configure backend app and complete development environment ([41b26a6](https://github.com/ifpebj-ti/consulta-laudos-solo/commit/41b26a6aba147830e42973189a5ce87401c3ef0c))
* **docker:** add component in docker ignore ([2896e75](https://github.com/ifpebj-ti/consulta-laudos-solo/commit/2896e75564eca2e28a8eebecd1b53c3278df117c))
* finaliza fluxo de homologacao, pdf sob demanda e portal do cliente ([03ba07c](https://github.com/ifpebj-ti/consulta-laudos-solo/commit/03ba07c08b5ce1b4129c703ded465ec5e1ecbfff))
* finaliza fluxo de homologacao, pdf sob demanda e portal do cliente ([8e46ed1](https://github.com/ifpebj-ti/consulta-laudos-solo/commit/8e46ed1a1125fbdea28d5325908d50ec598c9787))
* **front:** add pdf download simulation ([41027db](https://github.com/ifpebj-ti/consulta-laudos-solo/commit/41027dbfc7c6b743e717a23fe4af25c98de09a48))
* **frontend/analista:** destacar solicitante e organizar cabeçalho da página de análises ([8691a58](https://github.com/ifpebj-ti/consulta-laudos-solo/commit/8691a58dc59086c3e5d63177370c118074aadad6))
* **frontend/analista:** implementar contexto de analises, status e identificacao da amostra ([3955e54](https://github.com/ifpebj-ti/consulta-laudos-solo/commit/3955e541286499f51e9970a28d26a43db77546b4))
* **frontend/analista:** implementar login, registro de analise e homologacao de laudo ([1e0b9c8](https://github.com/ifpebj-ti/consulta-laudos-solo/commit/1e0b9c8c5335c10d568f4c19cf0dc0e5f6494a32))
* **frontend/analista:** implementar modal de nova amostra ([4eb98a8](https://github.com/ifpebj-ti/consulta-laudos-solo/commit/4eb98a817d83e018c517fff1d59092ff314a5c65))
* **frontend/analista:** implementar painel do analista com prazos e historico de laudos ([3b44469](https://github.com/ifpebj-ti/consulta-laudos-solo/commit/3b444692885a855d80a096c05d5b82c116c83217))
* **frontend/analista:** integrar analise e homologacao ao painel e ampliar cabecalho do laudo ([8a8d6f8](https://github.com/ifpebj-ti/consulta-laudos-solo/commit/8a8d6f86875a5d949c1810b671e6c0ddc21c2acf))
* **frontend/analista:** integrar calculos e persistencia de analises na interface ([2075358](https://github.com/ifpebj-ti/consulta-laudos-solo/commit/2075358ed736e4c3bc7d569da8b768538f71297a))
* **frontend/analista:** Na/K em cmolc, H+Al com fator NaOH, classe textural pelo triângulo, pendências e situações da análise ([b21841b](https://github.com/ifpebj-ti/consulta-laudos-solo/commit/b21841b42d5021cc6bd28356f759eaa268384aa4))
* **frontend/analista:** Na/K em cmolc, H+Al com fator NaOH, classe textural pelo triângulo, pendências e situações da análise ([3a78511](https://github.com/ifpebj-ti/consulta-laudos-solo/commit/3a78511886ede4405e772617900068631e11dd7f))
* **frontend/analista:** novos campos da amostra, busca, ordenação e paginação no painel e componentes de formulário próprios ([23ec0ff](https://github.com/ifpebj-ti/consulta-laudos-solo/commit/23ec0ff9ebabd0aef2b1dbdef0d636e55818e03b))
* **frontend/base:** cliente HTTP robusto, sessão com expiração, rotas protegidas, 404, tela de erro e aviso de conexão ([1ddce1c](https://github.com/ifpebj-ti/consulta-laudos-solo/commit/1ddce1cb183a3fabce572b35110cb5b76be898a2))
* **frontend/base:** cliente HTTP robusto, sessão com expiração, rotas protegidas, 404, tela de erro e aviso de conexão ([ef1c4b4](https://github.com/ifpebj-ti/consulta-laudos-solo/commit/ef1c4b4180ff422020c4ef1f3750d547f3d6bac5))
* **frontend/cliente:** implementar portal de consulta e detalhe do laudo ([9cfdc0a](https://github.com/ifpebj-ti/consulta-laudos-solo/commit/9cfdc0a613be1c90184544d182e79f1f947a949b))
* **frontend/cliente:** laudo com dados em destaque, estados da situação e download real do PDF ([22d9d11](https://github.com/ifpebj-ti/consulta-laudos-solo/commit/22d9d113bfecc454b67aece775f2e4b09d32056a))
* **frontend/cliente:** laudo com dados em destaque, estados da situação e download real do PDF ([5de6606](https://github.com/ifpebj-ti/consulta-laudos-solo/commit/5de660640eaac24744d24d36eaaf34021fb7088d))
* **frontend/core:** implementar contexto de autenticacao, guarda de rotas e clientes de API ([947e4a6](https://github.com/ifpebj-ti/consulta-laudos-solo/commit/947e4a614f70808fd6f05ba7c571c7838e67ccc0))
* **frontend/scaffold:** configurar Vite, TypeScript e estrutura base do projeto ([c0c8aaf](https://github.com/ifpebj-ti/consulta-laudos-solo/commit/c0c8aaf1375b341108adc4abdba0a1bb002737ef))
* **frontend/ui:** implementar componentes Modal e TextField ([04413dd](https://github.com/ifpebj-ti/consulta-laudos-solo/commit/04413ddd6eff2c12877aeda229aaf4537fc9fbfb))
* **frontend/ui:** implementar kit de componentes visuais e layout ([397e434](https://github.com/ifpebj-ti/consulta-laudos-solo/commit/397e4348300e52de48b7f192de46fd5d412e72fa))
* **frontend:** adiciona autenticacao com credenciais locais ([62f02d1](https://github.com/ifpebj-ti/consulta-laudos-solo/commit/62f02d1eb9c3a8618d2ce5d9d9116202e5cc2940))
* **frontend:** adiciona formulario de login local do poweruser ([e46bcf7](https://github.com/ifpebj-ti/consulta-laudos-solo/commit/e46bcf778f5374957a786b21bf3614a5318dba0a))
* **frontend:** adiciona gestao de auxiliares no painel analista ([f9e642c](https://github.com/ifpebj-ti/consulta-laudos-solo/commit/f9e642c718f9d9eda92d451a14e5e06b1edc4e36))
* **frontend:** adiciona listagem de amostras e novos metadados ([72347b0](https://github.com/ifpebj-ti/consulta-laudos-solo/commit/72347b024999d1dfbc7c5d53c6fdd08ac831de7e))
* **frontend:** adiciona metodos de login local e gestao de contas ([a121e0b](https://github.com/ifpebj-ti/consulta-laudos-solo/commit/a121e0be69def6be1c88372c5d6f42b69c3d8f26))
* **frontend:** adiciona tela de gestao de analistas principais ([28c85b0](https://github.com/ifpebj-ti/consulta-laudos-solo/commit/28c85b003c3d4e13b52d62d105a800b6f87d9978))
* **frontend:** atualiza tipos de autenticacao e perfis de analista ([633cf8d](https://github.com/ifpebj-ti/consulta-laudos-solo/commit/633cf8da82ba3bbaae832fc06b530c139699fc69))
* **frontend:** client portal and analyst module ([17222b4](https://github.com/ifpebj-ti/consulta-laudos-solo/commit/17222b41d45448a7917fe6c2cc7e94fdd9cf7810))
* **frontend:** configura rotas para poweruser analistas e equipe ([8b64c99](https://github.com/ifpebj-ti/consulta-laudos-solo/commit/8b64c9925620f9688b854d9baa45d383c347cc94))
* **frontend:** exibe nome e crea dinamicos no rodape do laudo ([d8bbf13](https://github.com/ifpebj-ti/consulta-laudos-solo/commit/d8bbf130653f8d4f737ae8ba46f2616007eb2e82))
* **frontend:** oculta login local, exibe versao da tag e ajusta textos de desativacao ([61c5031](https://github.com/ifpebj-ti/consulta-laudos-solo/commit/61c5031a028abfb0ab904edc81fd7bde0dd50241))
* **frontend:** refactor front end design ([985830f](https://github.com/ifpebj-ti/consulta-laudos-solo/commit/985830fb40288fcc1666501915e04687bc83ae46))
* **frontend:** repassa dados do responsavel tecnico a homologacao ([23576f2](https://github.com/ifpebj-ti/consulta-laudos-solo/commit/23576f2161b816b31085741a9e619af368c4dbed))
* **frontend:** sincroniza amostras e isola cache por analista ([0866e2e](https://github.com/ifpebj-ti/consulta-laudos-solo/commit/0866e2e804ad4541e310a169ce02df7a91fe473a))
* **frontend:** suporta multiplas roles na rota protegida ([a98e541](https://github.com/ifpebj-ti/consulta-laudos-solo/commit/a98e5417b4c2da8e072d368751a4a6cd32ac5852))
* Initialize FastAPI application in main.py ([edf924f](https://github.com/ifpebj-ti/consulta-laudos-solo/commit/edf924f854484345be886f4947b69e6f45e44323))
* Initializing initial configs for dev environment and monorepo structure ([edb87e4](https://github.com/ifpebj-ti/consulta-laudos-solo/commit/edb87e4a6af7942b4296a3b217ccb56cdef58d48))
* Initializing initial configs for dev environment and monorepo structure ([#1](https://github.com/ifpebj-ti/consulta-laudos-solo/issues/1)) ([f6211d5](https://github.com/ifpebj-ti/consulta-laudos-solo/commit/f6211d5c90d4db4aa5e1e1658c4c777fe5c4a479))
* **models:** definir modelos de analise de solo e schemas pydantic ([2bef16d](https://github.com/ifpebj-ti/consulta-laudos-solo/commit/2bef16d847a5b16279b2e42416932b61b632d37e))
* **sync:** Atualizando develop com a main ([0421733](https://github.com/ifpebj-ti/consulta-laudos-solo/commit/0421733e07c523147beb9f13710426c4132f8949))
* Update Dependabot configuration for package directories ([ef2a4b5](https://github.com/ifpebj-ti/consulta-laudos-solo/commit/ef2a4b501248bb71216ecc8306625e497670cbc9))


### Bug Fixes

* **analises:** aplica tipos estritos e validacao de dominio agronomico no backend ([4243f0e](https://github.com/ifpebj-ti/consulta-laudos-solo/commit/4243f0e437205c9cb3eceecde895d2b3d82d5ed9)), closes [#127](https://github.com/ifpebj-ti/consulta-laudos-solo/issues/127) [#115](https://github.com/ifpebj-ti/consulta-laudos-solo/issues/115)
* **analises:** garante lock otimista atomico e trata corrida com 409 ([ce7c1d6](https://github.com/ifpebj-ti/consulta-laudos-solo/commit/ce7c1d67b9c9a4c4db7a57bd0e52032798c2b830))
* **analises:** garante lock otimista atomico e trata corrida com 409 ([eefd964](https://github.com/ifpebj-ti/consulta-laudos-solo/commit/eefd9648f9265f792943d6300f548d0da396e6f5)), closes [#118](https://github.com/ifpebj-ti/consulta-laudos-solo/issues/118) [#124](https://github.com/ifpebj-ti/consulta-laudos-solo/issues/124)
* **analises:** usa fator de diluicao do fosforo e fator NaOH no calculo oficial ([f47a091](https://github.com/ifpebj-ti/consulta-laudos-solo/commit/f47a09152c8cd67682bafdb6e997f57294eac741)), closes [#116](https://github.com/ifpebj-ti/consulta-laudos-solo/issues/116)
* **auth:** move controle de lockout da consulta publica para o servidor ([7b4e5cd](https://github.com/ifpebj-ti/consulta-laudos-solo/commit/7b4e5cdec89c7540fc6e5c6d46b011afa48335b5)), closes [#137](https://github.com/ifpebj-ti/consulta-laudos-solo/issues/137)
* **backend/laudos:** resolver conflito com a develop no schema e nos testes da amostra ([0a8eafb](https://github.com/ifpebj-ti/consulta-laudos-solo/commit/0a8eafbd9a9d84c10ba6e80934e878a7f3f983ae))
* **backend/security:** sanear manipulacao de caminhos de pdf contra p… ([f13adc3](https://github.com/ifpebj-ti/consulta-laudos-solo/commit/f13adc36ecaad107befd2a416de327bd37ce7d19))
* **backend/security:** sanear manipulacao de caminhos de pdf contra path injection ([92a5d57](https://github.com/ifpebj-ti/consulta-laudos-solo/commit/92a5d575971f2db4754534b05eda1fa1d51033e3))
* **backend:** adicionar dependencia requests para transporte do google-auth ([ceb3e34](https://github.com/ifpebj-ti/consulta-laudos-solo/commit/ceb3e34d4bcbc987f4a7fcad35fa31bc2e3b57b8))
* **backend:** atualiza libc6 e openssl da imagem e invalida cache do apt upgrade ([4b842f1](https://github.com/ifpebj-ti/consulta-laudos-solo/commit/4b842f1a0374ac31196ccfe8ac3de6b981deaae2)), closes [#118](https://github.com/ifpebj-ti/consulta-laudos-solo/issues/118) [#124](https://github.com/ifpebj-ti/consulta-laudos-solo/issues/124)
* **backend:** falhar na inicializacao sem banco e enviar Cross-Origin-Resource-Policy ([2fde4ff](https://github.com/ifpebj-ti/consulta-laudos-solo/commit/2fde4ffa81975c78aa4e6bb59ff55cb97e3b7fb2))
* **backend:** gravar o SQLite em /app/data e nao copiar bancos locais para a imagem ([09aff40](https://github.com/ifpebj-ti/consulta-laudos-solo/commit/09aff40c73fff2a8a3d932cd7d62d08b71eca4e1))
* **backend:** rate limiting pre-guard contabilizando 4xx (FND-01) ([68235d4](https://github.com/ifpebj-ti/consulta-laudos-solo/commit/68235d47be5e117d3f53f6ffc5cc5d8f41b5ec99))
* **backend:** recusar mock auth e JWT padrao em staging e production ([b9f1321](https://github.com/ifpebj-ti/consulta-laudos-solo/commit/b9f132113c72615fc5e01555a8bd113047749605))
* **backend:** restringir CORS a origens configuradas ([e04813b](https://github.com/ifpebj-ti/consulta-laudos-solo/commit/e04813bbdf1b8d1ad6234783d262a23553b64701))
* **deps:** atualiza dependencias vulneraveis no frontend e backend ([8d12ff1](https://github.com/ifpebj-ti/consulta-laudos-solo/commit/8d12ff1c60535f09ef39dd188e6079fad84dde5c))
* **frontend/nginx:** 404 real para assets ausentes e publicar security.txt (FND-17) ([10f8c2c](https://github.com/ifpebj-ti/consulta-laudos-solo/commit/10f8c2c15a0db3c0235806c3ac7fb1bca7faa3bb))
* **frontend:** atualiza libxml2 da imagem e invalida cache do apk upgrade ([e65b5a2](https://github.com/ifpebj-ti/consulta-laudos-solo/commit/e65b5a290cf50be33af6d94378b784cf928fd638))
* **frontend:** compilar o frontend na arquitetura do runner no build multi-arch ([d47542e](https://github.com/ifpebj-ti/consulta-laudos-solo/commit/d47542e568f5ebfb491b21d33248acee5cf4663f))
* **frontend:** compilar o frontend na arquitetura do runner no build multi-arch ([e5b49fe](https://github.com/ifpebj-ti/consulta-laudos-solo/commit/e5b49fe29027248fa352146b837b780abdf71eaa))
* **frontend:** corrige status, metadados e amplia testes com cobertura ([6f5428b](https://github.com/ifpebj-ti/consulta-laudos-solo/commit/6f5428b3c951364d277c0b3f87f482887411e93f))
* **frontend:** corrige status, metadados e amplia testes com cobertura ([79036da](https://github.com/ifpebj-ti/consulta-laudos-solo/commit/79036dabe04d931c23e54d1f1dcdfaee647d49e0))
* **frontend:** tipa sobrecargas de listarAmostras sem any ([0846ca5](https://github.com/ifpebj-ti/consulta-laudos-solo/commit/0846ca58833dd3d800f08869fab066bb06178474))
* **frontend:** validar respostas da API, PDF corrompido, 412, Retry-After e transição do aviso de PDF ([2536c76](https://github.com/ifpebj-ti/consulta-laudos-solo/commit/2536c768458fd544feb9f696315e5a01cacdbae5))
* **nginx:** corrigir open redirect, HSTS, server_tokens e vhost catch-all (FND-06, FND-15, FND-16) ([d288a2a](https://github.com/ifpebj-ti/consulta-laudos-solo/commit/d288a2af93df1778e27d162f3d4716c889d6a1bd))
* **security:** corrigir FND-01, FND-06, FND-09, FND-15, FND-16, FND-17 ([94d0884](https://github.com/ifpebj-ti/consulta-laudos-solo/commit/94d0884eef40dcdf674f0fdfa539baa1fc30aafd))
* **validacao:** unifica validadores de CPF e protocolo antes dos guards ([1786f6f](https://github.com/ifpebj-ti/consulta-laudos-solo/commit/1786f6f4bd9f26b6b7fbe4ddf7e6e37eb23d90e9)), closes [#125](https://github.com/ifpebj-ti/consulta-laudos-solo/issues/125) [#139](https://github.com/ifpebj-ti/consulta-laudos-solo/issues/139)

## [0.2.11] - (em andamento)

### 🔒 Segurança (auditoria dezembro/2026)

- **Backend:** middleware ASGI de rate limiting pré-guard: contabiliza 401/403/422 antes de qualquer `Depends`, com chave normalizada sem path params (FND-01)
- **Backend:** trilha de auditoria append-only (`audit_log`) para login, gestão de contas, criação, rascunho, processamento e homologação de laudo (FND-09)
- **Backend:** `CORS_ALLOWED_ORIGINS` obrigatório em staging/production, sem curinga (FND-09)
- **Nginx gateway:** redirect 301 usa `geoforms.tech` fixo em vez de `$host`; vhosts catch-all com `return 444` recusam `Host` desconhecido (FND-06)
- **Nginx gateway:** `Strict-Transport-Security` com `includeSubDomains; preload` cobre `/api/*` e `/assets/*` (FND-15)
- **Nginx gateway:** `server_name` explícito em todos os vhosts e `X-Request-ID` propagado (FND-16)
- **Frontend Nginx:** bloco de extensões de arquivo com `try_files $uri =404` antes do catch-all SPA — assets ausentes retornam 404 real (FND-17)
- **Frontend:** `/.well-known/security.txt` publicado (RFC 9116) (FND-17)

---

## [0.2.9](https://github.com/ifpebj-ti/consulta-laudos-solo/compare/consulta-laudos-solo-v0.2.7...consulta-laudos-solo-v0.2.9) (2026-11-26)


### Features

* **frontend:** oculta login local, exibe versao da tag e ajusta textos de desativacao ([61c5031](https://github.com/ifpebj-ti/consulta-laudos-solo/commit/61c5031a028abfb0ab904edc81fd7bde0dd50241))


### Bug Fixes

* **backend:** falhar na inicializacao sem banco e enviar Cross-Origin-Resource-Policy ([2fde4ff](https://github.com/ifpebj-ti/consulta-laudos-solo/commit/2fde4ffa81975c78aa4e6bb59ff55cb97e3b7fb2))
* **backend:** gravar o SQLite em /app/data e nao copiar bancos locais para a imagem ([09aff40](https://github.com/ifpebj-ti/consulta-laudos-solo/commit/09aff40c73fff2a8a3d932cd7d62d08b71eca4e1))
* **backend:** recusar mock auth e JWT padrao em staging e production ([b9f1321](https://github.com/ifpebj-ti/consulta-laudos-solo/commit/b9f132113c72615fc5e01555a8bd113047749605))
* **backend:** restringir CORS a origens configuradas ([e04813b](https://github.com/ifpebj-ti/consulta-laudos-solo/commit/e04813bbdf1b8d1ad6234783d262a23553b64701))
* **frontend:** compilar o frontend na arquitetura do runner no build multi-arch ([d47542e](https://github.com/ifpebj-ti/consulta-laudos-solo/commit/d47542e568f5ebfb491b21d33248acee5cf4663f))
* **frontend:** compilar o frontend na arquitetura do runner no build multi-arch ([e5b49fe](https://github.com/ifpebj-ti/consulta-laudos-solo/commit/e5b49fe29027248fa352146b837b780abdf71eaa))
* **frontend:** corrige status, metadados e amplia testes com cobertura ([6f5428b](https://github.com/ifpebj-ti/consulta-laudos-solo/commit/6f5428b3c951364d277c0b3f87f482887411e93f))
* **frontend:** corrige status, metadados e amplia testes com cobertura ([79036da](https://github.com/ifpebj-ti/consulta-laudos-solo/commit/79036dabe04d931c23e54d1f1dcdfaee647d49e0))

## [0.2.7] - 2026-11-18
*Controle de acesso por perfis e gestão de analistas. Publicada a partir da `develop`, fora do fluxo correto (ver nota abaixo).*

### 🚀 Novidades
- **Backend / Usuários:** modelo de usuário com perfis (Power User, Analista, Auxiliar), login local com hash PBKDF2 e endpoints de gestão de analistas e auxiliares. A lista fixa de e-mails autorizados foi removida.
- **Backend / Laudos:** listagem de laudos com escopo por analista e novos metadados da amostra.
- **Frontend:** login local do Power User, gestão de analistas e de auxiliares, sincronização das amostras com o servidor e isolamento do cache por analista.
- **Frontend / Laudo:** nome e CREA do responsável técnico exibidos no rodapé do laudo.

### 🐛 Correções
- **Frontend:** validação das respostas da API, tratamento de PDF corrompido, HTTP 412 e `Retry-After`.

---

## Nota sobre as versões 0.2.6, 0.2.7 e 0.2.8

Essas versões foram fechadas fora do fluxo definido: as tags `v0.2.6` e `v0.2.7` apontam para commits da `develop`, e a `v0.2.8` nunca foi publicada (o PR da `release/v0.2.8` foi substituído). O conteúdo da 0.2.8 (esteira de CI/CD, cobertura de testes, E2E e governança) é entregue na **0.2.9**, a primeira versão no fluxo `develop → release/* → main → tag`. As tags antigas foram mantidas para não quebrar quem já usa essas imagens.

---
## [0.2.6] - 2026-11-11
*Revisão completa do frontend, testes automatizados e atualização de dependências.*

### 🚀 Novidades
- **Frontend / Base:** Cliente HTTP robusto, sessão com expiração, rotas protegidas por perfil, página 404, tela de erro e aviso de conexão. (PR #67)
- **Frontend / Cliente:** Laudo com dados em destaque, estados da situação e download real do PDF. (PR #67)
- **Frontend / Analista:** Na/K em cmolc/dm³, H+Al com fator NaOH, classe textural pelo triângulo do SBCS e situações da análise. (PR #67)
- **Frontend / Qualidade:** ESLint, Vitest e Testing Library adicionados ao projeto. (PR #67)

### 🔒 Segurança
- **Backend:** Atualização de dependências vulneráveis (`cryptography`, `google-auth`, `httpx`, `pytest`, `hypothesis`). (PR #68)
- **Infra/Docker:** Porta 8080 no frontend, cabeçalhos de segurança e cache no Nginx. (PR #67)

---
## [0.2.5] - 2026-11-04
*Melhorias de design, correção de bugs de login e aprimoramentos no painel do analista.*

### 🚀 Novidades
- **Backend / Autenticação:** Inclusão de novos e-mails de desenvolvedores (`glos@`, `gscb@`) na lista de permissões (`ANALISTAS_AUTORIZADOS`) para acesso à página de administração via Google Auth. (PR #65)
- **Frontend / Analista:** Inclusão de novos campos de amostra no cadastro e exibição. (PR #64)
- **Frontend / Analista:** Implementação de busca, ordenação e paginação na lista de amostras. (PR #64)
- **Frontend / Analista:** Reorganização do cabeçalho da análise, destacando o cliente/solicitante. (PR #64)
- **Backend / Laudos:** Adicionadas validações rigorosas para campos de recebimento, tipo de análise e cultura. (PR #64)

### 🔄 Alterações
- **Frontend / Design:** Refatoração global do design visual (Minimalista). Aplicação de paleta de cores única, fonte Inter local, grade de 8px e foco visível em verde. Componentes base (`Button`, `Modal`, `Card`, etc.) e layouts padronizados, reduzindo o tamanho do CSS em build. (PR #63)

---

## [0.2.4] - 2026-10-19
*Correções de pipeline e build de imagem.*

### 🐛 Correções
- **Infra/Docker:** Correção na coleta de variáveis do Vite (`VITE_*`) durante o build da imagem do frontend para compilação correta com chave de login Google. (PR #58, #59)

---

## [0.2.3] - 2026-10-07
*Correções de ambiente containerizado.*

### 🐛 Correções
- **Infra/Docker:** Resolvido o conflito de portas (80 vs 8080) entre a aplicação Frontend e o proxy NGINX na inicialização do container. (PR #55, #56)

---

## [0.2.2] - 2026-09-29
*Atualizações de infraestrutura, segurança e bibliotecas base.*

### 🔒 Segurança
- **Backend:** Saneamento da manipulação de caminhos de arquivos PDF para mitigar vulnerabilidades de *Path Traversal / Path Injection* reportadas pelo CodeQL. (PR #42)
- **CI/CD:** Correção de vulnerabilidades apontadas pelo Trivy referentes à falta de definição de escopo no pipeline. (PR #46)

### 🐛 Correções
- **Deploy:** Correção do apontamento da pasta de módulos do Terraform. (PR #37, #38)
- **CI/CD:** Correção no fluxo de build e publicação da imagem no GitHub Container Registry (GHCR). (PR #36)

### ⚙️ Manutenção
- **Infraestrutura/AWS:** Alteração do tipo de instância EC2 para enquadramento no modelo *Free Tier*, visto que o suporte à instância anterior foi descontinuado. (PR #39, #40, #41)
- **CI/CD:** Revisão e manutenção da esteira, incluindo módulos HCL (Terraform), adição do job de deploy via GitHub Actions e remoção do deploy direto pela EC2. (PR #31)
- **Dependências / Frontend:** Atualização majoritária do `vite` para `8.3.1` e do `@vitejs/plugin-react` para `6.1.1` (requerido para compatibilidade). (PR #34, #44, #45)
- **Dependências / Frontend:** Atualização do pacote `react-router` e `react-router-dom` para a versão `7.18.4`. (PR #32)

---

## [0.2.0] - 2026-09-26
*Integração final entre frontend, backend e rotinas laboratoriais.*

### 🚀 Novidades
- **Frontend / Portal do Cliente:** Interface para consulta de laudos utilizando Protocolo e CPF. Exibição de detalhes da amostra e integração com download do PDF gerado. (PR #23)
- **Frontend / Portal do Analista:** Criação do painel de administração (`/analista`) com fluxo completo de registro de análises (Química e Granulometria), controle de status e histórico. (PR #27)
- **Frontend / Rotina Laboratorial:** Funcionalidade de calibração iterativa de Fósforo (regressão linear de 5 pontos com gráfico em tempo real). Cálculos automáticos do Complexo Sortivo/CTC baseados nos fatores de conversão oficiais do laboratório. (PR #23)
- **Backend / Rotinas:** Módulo completo de backend para receber análises, suportar endpoints do analista e validar dados de entrada. (PR #28)
- **Autenticação:** Implementação real de autenticação OAuth via Google Identity Services (`/api/auth/google`) e autorização baseada em tokens de sessão. (PR #20, #23)

### ⚙️ Manutenção
- **CI/CD:** Implementação de análise de segurança estática (SAST) e correções no deploy automático (Continuous Deployment) para o ambiente AWS. (PR #25)
- **Dependências:** Adição do `Dependabot` para escaneamento e atualização automática de pacotes dos ecossistemas `npm` e `pip`. (PR #22, #24)

---

## [0.1.0] - 2026-09-23
*Configurações iniciais, arquitetura e fundação do projeto.*

### 🚀 Novidades
- **Arquitetura:** Definição da estrutura inicial em `monorepo` contemplando `apps/frontend` e `apps/backend`. (PR #1)
- **Backend:** Configuração da aplicação Python + Uvicorn utilizando FastAPI. (PR #1, #19)
- **Frontend:** Inicialização da aplicação React com Vite e TypeScript. (PR #1)
- **Infraestrutura:** Inclusão das rotinas de GitHub Actions e configuração da infraestrutura base como código (IaC) utilizando Terraform (HCL). (PR #1)

[0.2.7]: https://github.com/ifpebj-ti/consulta-laudos-solo/compare/v0.2.6...v0.2.7
[0.2.6]: https://github.com/ifpebj-ti/consulta-laudos-solo/compare/v0.2.5...v0.2.6
[0.2.5]: https://github.com/ifpebj-ti/consulta-laudos-solo/compare/v0.2.4...v0.2.5
[0.2.4]: https://github.com/ifpebj-ti/consulta-laudos-solo/compare/v0.2.3...v0.2.4
[0.2.3]: https://github.com/ifpebj-ti/consulta-laudos-solo/compare/v0.2.2...v0.2.3
[0.2.2]: https://github.com/ifpebj-ti/consulta-laudos-solo/compare/v0.2.0...v0.2.2
[0.2.0]: https://github.com/ifpebj-ti/consulta-laudos-solo/compare/v0.1.0...v0.2.0
[0.1.0]: https://github.com/ifpebj-ti/consulta-laudos-solo/releases/tag/v0.1.0
