import { useState } from 'react';
import { BrandMark } from '@/components/layout/BrandMark';
import { Button } from '@/components/ui/Button';
import { Modal } from '@/components/ui/Modal';
import { FUNCIONALIDADES } from '@/config/ambiente';
import {
  calcularComplexoSortivo,
  calcularConcentracaoFosforo,
  fatorDiluicaoAplicado,
  calcularGranulometria,
  calcularAcidezPotencial,
  calcularValorLiquido,
  classificarTextura,
  converterKParaCmolc,
  converterNaParaCmolc,
} from './calculos';
import { formatarData, hojeIso } from './statusAmostra';
import { ROTULOS_TIPO_ANALISE, type DadosAnalise } from './tipos';
import type { ProcessarAnaliseApiResponse } from '@/services/analiseService';
import './analista.css';
import './HomologacaoView.css';

export type ResultadoHomologacao = { ok: true; simulado: boolean } | { ok: false; mensagem: string };

interface HomologacaoViewProps {
  dados: DadosAnalise;
  calculosOficiais?: ProcessarAnaliseApiResponse['dados']['calculosOficiais'] | null;
  responsavel?: string | null;
  responsavelNome?: string | null;
  crea?: string | null;
  responsavelCrea?: string | null;
  jaLiberado?: boolean;
  processada?: boolean;
  podeHomologar?: boolean;
  onVoltarParaEdicao: () => void;
  onHomologar: () => Promise<ResultadoHomologacao>;
}

export function HomologacaoView({
  dados,
  calculosOficiais = null,
  responsavel,
  responsavelNome,
  crea,
  responsavelCrea,
  jaLiberado = false,
  processada = true,
  podeHomologar = true,
  onVoltarParaEdicao,
  onHomologar,
}: HomologacaoViewProps) {
  const [liberadoLocal, setLiberadoLocal] = useState(false);
  const liberado = jaLiberado || liberadoLocal;
  const [simulado, setSimulado] = useState(false);
  const [confirmando, setConfirmando] = useState(false);
  const [homologando, setHomologando] = useState(false);
  const [erro, setErro] = useState<string | null>(null);
  const [linkCopiado, setLinkCopiado] = useState(false);
  const indisponivel = !FUNCIONALIDADES.homologacaoServidor && !import.meta.env.DEV;
  const bloqueadaPorProcessamento = !processada && !liberado;
  const bloqueadaPorPerfil = !podeHomologar && !liberado;

  async function copiarLinkCliente() {
    const proto = dados.identificacao.protocolo?.trim();
    if (!proto) return;
    const url = `${window.location.origin}/cliente?protocolo=${encodeURIComponent(proto)}`;
    try {
      await navigator.clipboard.writeText(url);
      setLinkCopiado(true);
      window.setTimeout(() => setLinkCopiado(false), 2500);
    } catch {
      setLinkCopiado(false);
    }
  }

  async function confirmar() {
    if (homologando) return;
    setHomologando(true);
    setErro(null);
    const resultado = await onHomologar();
    setHomologando(false);
    setConfirmando(false);
    if (resultado.ok) {
      setLiberadoLocal(true);
      setSimulado(resultado.simulado);
    } else {
      setErro(resultado.mensagem);
    }
  }
  const { identificacao, quimica, granulometria, calibracao } = dados;
  const temContato = Boolean(identificacao.email || identificacao.telefone);

  const granulometriaCalcLocal = calcularGranulometria(granulometria);
  const resultadoFosforoLocal = calibracao
    ? calcularConcentracaoFosforo(quimica.fosforoAbsBruta, calibracao, fatorDiluicaoAplicado(quimica.fatorDiluicaoFosforo))
    : null;

  const num = (val: unknown, fallback: number): number =>
    typeof val === 'number' && Number.isFinite(val) ? val : fallback;
  const rel = (val: unknown, fallback: number | null): number | null =>
    val === null ? null : typeof val === 'number' && Number.isFinite(val) ? val : fallback;

  const fosforoConcentracao =
    typeof calculosOficiais?.fosforo?.concentracaoFinal === 'number' &&
    Number.isFinite(calculosOficiais.fosforo.concentracaoFinal)
      ? calculosOficiais.fosforo.concentracaoFinal
      : (resultadoFosforoLocal?.fosforo ?? null);

  const liquidoCa = num(calculosOficiais?.valoresLiquidos?.calcio, calcularValorLiquido(quimica.calcio.medido, quimica.calcio.branco));
  const liquidoMg = num(
    calculosOficiais?.valoresLiquidos?.magnesio,
    calcularValorLiquido(quimica.magnesio.medido, quimica.magnesio.branco),
  );
  const liquidoAl = num(
    calculosOficiais?.valoresLiquidos?.aluminio,
    calcularValorLiquido(quimica.aluminio.medido, quimica.aluminio.branco),
  );
  const liquidoHAl = num(
    calculosOficiais?.valoresLiquidos?.acidezPotencial,
    calcularAcidezPotencial(
      quimica.acidezPotencial.medido,
      quimica.acidezPotencial.branco,
      quimica.acidezPotencial.fator,
    ),
  );

  const naCmolc = num(calculosOficiais?.conversoes?.sodioCmolc, converterNaParaCmolc(quimica.sodioMgL));
  const kCmolc = num(calculosOficiais?.conversoes?.potassioCmolc, converterKParaCmolc(quimica.potassioMgL));
  const complexoSortivoLocal = calcularComplexoSortivo({
    ca: liquidoCa,
    mg: liquidoMg,
    al: liquidoAl,
    hAl: liquidoHAl,
    naCmolc,
    kCmolc,
  });
  const csApi = calculosOficiais?.complexoSortivo;
  const complexoSortivo = {
    somaBases: num(csApi?.somaBases, complexoSortivoLocal.somaBases),
    ctcEfetiva: num(csApi?.ctcEfetiva, complexoSortivoLocal.ctcEfetiva),
    ctcPotencial: num(csApi?.ctcPotencial, complexoSortivoLocal.ctcPotencial),
    saturacaoBases: num(csApi?.saturacaoBases, complexoSortivoLocal.saturacaoBases),
    saturacaoAluminio: num(csApi?.saturacaoAluminio, complexoSortivoLocal.saturacaoAluminio),
    relacaoCaMg: rel(csApi?.relacaoCaMg, complexoSortivoLocal.relacaoCaMg),
    relacaoCaK: rel(csApi?.relacaoCaK, complexoSortivoLocal.relacaoCaK),
    relacaoMgK: rel(csApi?.relacaoMgK, complexoSortivoLocal.relacaoMgK),
  };

  const pctAreia =
    typeof calculosOficiais?.granulometria?.pctAreia === 'number'
      ? calculosOficiais.granulometria.pctAreia
      : granulometriaCalcLocal.pctAreia;
  const pctSilte =
    typeof calculosOficiais?.granulometria?.pctSilte === 'number'
      ? calculosOficiais.granulometria.pctSilte
      : granulometriaCalcLocal.pctSilte;
  const pctArgila =
    typeof calculosOficiais?.granulometria?.pctArgila === 'number'
      ? calculosOficiais.granulometria.pctArgila
      : granulometriaCalcLocal.pctArgila;

  const classeTexturalLocal =
    granulometriaCalcLocal.pctAreia !== null &&
    granulometriaCalcLocal.pctSilte !== null &&
    granulometriaCalcLocal.pctArgila !== null
      ? classificarTextura(granulometriaCalcLocal.pctAreia, granulometriaCalcLocal.pctSilte, granulometriaCalcLocal.pctArgila)
      : null;
  const classeTextural =
    typeof calculosOficiais?.granulometria?.classeTextural === 'string' && calculosOficiais.granulometria.classeTextural
      ? calculosOficiais.granulometria.classeTextural
      : classeTexturalLocal;

  const formatarRelacao = (valor: number | null) => (valor === null ? '—' : valor.toFixed(2));

  return (
    <div>
      <div className="laudo-doc">
        <div className="laudo-doc__topo">
          <div className="laudo-doc__marca">
            <BrandMark />
          </div>
          <div className="laudo-doc__protocolo">
            Protocolo
            <strong>{identificacao.protocolo || '—'}</strong>
          </div>
        </div>

        <div className="laudo-doc__grid-info">
          <div className={`info-box ${temContato ? '' : 'info-box--largo'}`.trim()}>
            <span>Proprietário/Solicitante</span>
            <strong>{identificacao.solicitante || '—'}</strong>
          </div>
          {temContato && (
            <div className="info-box info-box--contato">
              <span>Contato</span>
              {identificacao.email && <strong>{identificacao.email}</strong>}
              {identificacao.telefone && <strong>{identificacao.telefone}</strong>}
            </div>
          )}
          <div className="info-box">
            <span>Ref. do Laboratório</span>
            <strong>{identificacao.protocolo || '—'}</strong>
          </div>
          <div className="info-box">
            <span>Tipo da Análise</span>
            <strong>{identificacao.tipoAnalise ? ROTULOS_TIPO_ANALISE[identificacao.tipoAnalise] : '—'}</strong>
          </div>
          <div className="info-box">
            <span>Nome e Localização da Propriedade</span>
            <strong>
              {identificacao.propriedade || '—'}
              {identificacao.localizacao ? ` · ${identificacao.localizacao}` : ''}
            </strong>
          </div>
          <div className="info-box">
            <span>Identificação da Área</span>
            <strong>{identificacao.areaIdentificacao || '—'}</strong>
          </div>
          <div className="info-box">
            <span>Área (ha)</span>
            <strong>{identificacao.areaHectares || '—'}</strong>
          </div>
          <div className="info-box">
            <span>Prof. de Coleta da Amostra</span>
            <strong>{identificacao.profundidadeColeta || '—'}</strong>
          </div>
          <div className="info-box">
            <span>Recebimento da Amostra</span>
            <strong>{formatarData(identificacao.dataRecebimento)}</strong>
          </div>
          <div className="info-box">
            <span>Data de Emissão</span>
            <strong>{formatarData(identificacao.dataEmissao || hojeIso())}</strong>
          </div>
          <div className="info-box">
            <span>Cultivo</span>
            <strong>{identificacao.cultivo || '—'}</strong>
          </div>
          <div className="info-box">
            <span>Cultura Existente</span>
            <strong>{identificacao.culturaExistente || '—'}</strong>
          </div>
        </div>

        <div className="laudo-table-wrap">
          <p className="laudo-title">Atributos Químicos e Complexo Sortivo</p>
          <table className="laudo-table">
            <thead>
              <tr>
                <th>Parâmetro</th>
                <th>Valor</th>
                <th>Unidade</th>
              </tr>
            </thead>
            <tbody>
              <tr>
                <td>pH (H₂O)</td>
                <td className="valor">{quimica.ph.toFixed(2)}</td>
                <td>—</td>
              </tr>
              <tr>
                <td>Fósforo (P)</td>
                <td className="valor">{fosforoConcentracao !== null ? fosforoConcentracao.toFixed(2) : '—'}</td>
                <td>{fosforoConcentracao !== null ? 'mg/dm³' : 'calibração pendente'}</td>
              </tr>
              <tr>
                <td>Cálcio (Ca)</td>
                <td className="valor">{liquidoCa.toFixed(2)}</td>
                <td>cmolc/dm³</td>
              </tr>
              <tr>
                <td>Magnésio (Mg)</td>
                <td className="valor">{liquidoMg.toFixed(2)}</td>
                <td>cmolc/dm³</td>
              </tr>
              <tr>
                <td>Sódio (Na)</td>
                <td className="valor">{naCmolc.toFixed(2)}</td>
                <td>cmolc/dm³</td>
              </tr>
              <tr>
                <td>Potássio (K)</td>
                <td className="valor">{kCmolc.toFixed(2)}</td>
                <td>cmolc/dm³</td>
              </tr>
              <tr>
                <td>Alumínio (Al)</td>
                <td className="valor">{liquidoAl.toFixed(2)}</td>
                <td>cmolc/dm³</td>
              </tr>
              <tr>
                <td>Acidez Potencial (H+Al)</td>
                <td className="valor">{liquidoHAl.toFixed(2)}</td>
                <td>cmolc/dm³</td>
              </tr>
            </tbody>
          </table>
        </div>

        <div className="laudo-table-wrap">
          <p className="laudo-title">Complexo Sortivo, CTC e Relações entre Bases</p>
          <table className="laudo-table">
            <thead>
              <tr>
                <th>Índice</th>
                <th>Sigla</th>
                <th>Valor</th>
                <th>Unidade</th>
              </tr>
            </thead>
            <tbody>
              <tr>
                <td>Soma de Bases</td>
                <td>SB</td>
                <td className="valor">{complexoSortivo.somaBases.toFixed(2)}</td>
                <td>cmolc/dm³</td>
              </tr>
              <tr>
                <td>CTC Efetiva</td>
                <td>t</td>
                <td className="valor">{complexoSortivo.ctcEfetiva.toFixed(2)}</td>
                <td>cmolc/dm³</td>
              </tr>
              <tr>
                <td>CTC Potencial</td>
                <td>T</td>
                <td className="valor">{complexoSortivo.ctcPotencial.toFixed(2)}</td>
                <td>cmolc/dm³</td>
              </tr>
              <tr>
                <td>Saturação por Bases</td>
                <td>V%</td>
                <td className="valor">{complexoSortivo.saturacaoBases.toFixed(2)}</td>
                <td>%</td>
              </tr>
              <tr>
                <td>Saturação por Alumínio</td>
                <td>m%</td>
                <td className="valor">{complexoSortivo.saturacaoAluminio.toFixed(2)}</td>
                <td>%</td>
              </tr>
              <tr>
                <td>Relação Ca/Mg</td>
                <td>—</td>
                <td className="valor">{formatarRelacao(complexoSortivo.relacaoCaMg)}</td>
                <td>—</td>
              </tr>
              <tr>
                <td>Relação Ca/K</td>
                <td>—</td>
                <td className="valor">{formatarRelacao(complexoSortivo.relacaoCaK)}</td>
                <td>—</td>
              </tr>
              <tr>
                <td>Relação Mg/K</td>
                <td>—</td>
                <td className="valor">{formatarRelacao(complexoSortivo.relacaoMgK)}</td>
                <td>—</td>
              </tr>
            </tbody>
          </table>
        </div>

        <div className="laudo-table-wrap">
          <p className="laudo-title">Atributos Físicos</p>
          <table className="laudo-table">
            <thead>
              <tr>
                <th>Parâmetro</th>
                <th>Valor</th>
                <th>Unidade</th>
              </tr>
            </thead>
            <tbody>
              <tr>
                <td>Areia</td>
                <td className="valor">{pctAreia !== null ? pctAreia.toFixed(1) : '—'}</td>
                <td>%</td>
              </tr>
              <tr>
                <td>Silte</td>
                <td className="valor">{pctSilte !== null ? pctSilte.toFixed(1) : '—'}</td>
                <td>%</td>
              </tr>
              <tr>
                <td>Argila</td>
                <td className="valor">{pctArgila !== null ? pctArgila.toFixed(1) : '—'}</td>
                <td>%</td>
              </tr>
              <tr>
                <td>Classe Textural</td>
                <td className="valor" style={{ textAlign: 'left' }}>
                  {classeTextural ?? 'A classificar'}
                </td>
                <td>—</td>
              </tr>
            </tbody>
          </table>
        </div>

        <div className="laudo-doc__rodape">
          <div className="resp-tecnico">
            <strong>{responsavelNome || responsavel || 'Responsável Técnico não informado'}</strong>
            Responsável Técnico(a) &middot; {responsavelCrea || crea || 'CREA não informado'}
            <br />
            Laboratório de Solos &middot; IFPE Campus Belo Jardim
          </div>
        </div>
      </div>

      <div className="homolog-cta">
        <div aria-live="polite" className="homolog-cta__mensagens">
          {liberado ? (
            <p className="homolog-cta__aviso homolog-cta__aviso--sucesso">
              {simulado
                ? 'Laudo marcado como concluído apenas neste navegador (ambiente de desenvolvimento, sem servidor).'
                : 'Laudo homologado e liberado para o cliente.'}
            </p>
          ) : (
            <p className="homolog-cta__aviso">
              Ao homologar, o status da análise será alterado para <strong>“Concluído”</strong> e o laudo em PDF ficará
              disponível na área de consulta pública do cliente.
            </p>
          )}
          {erro && (
            <p className="form-alert-erro" role="alert">
              {erro}
            </p>
          )}
        </div>
        {!liberado && (
          <Button variant="ghost" lg onClick={onVoltarParaEdicao} disabled={homologando}>
            Voltar para Edição
          </Button>
        )}
        {identificacao.protocolo && (
          <Button variant="ghost" lg onClick={() => void copiarLinkCliente()}>
            {linkCopiado ? 'Link Copiado!' : 'Copiar Link para o Cliente'}
          </Button>
        )}
        <Button
          variant="primary"
          lg
          onClick={() => {
            setErro(null);
            setConfirmando(true);
          }}
          disabled={liberado || homologando || indisponivel || bloqueadaPorProcessamento || bloqueadaPorPerfil}
          aria-describedby={
            indisponivel
              ? 'homologacao-indisponivel'
              : bloqueadaPorProcessamento
                ? 'homologacao-nao-processada'
                : bloqueadaPorPerfil
                  ? 'homologacao-restrita-analista'
                  : undefined
          }
        >
          {liberado ? 'Laudo Liberado' : homologando ? 'Homologando...' : 'Homologar e Liberar Laudo'}
        </Button>
        {bloqueadaPorPerfil && (
          <p id="homologacao-restrita-analista" className="homolog-cta__aviso">
            Apenas o Analista Principal (responsável técnico com CREA) pode homologar e liberar o laudo.
          </p>
        )}
        {bloqueadaPorProcessamento && (
          <p id="homologacao-nao-processada" className="homolog-cta__aviso">
            A análise ainda não foi processada. Volte para a edição e use "Salvar e Processar Cálculos" antes de homologar.
          </p>
        )}
        {indisponivel && (
          <p id="homologacao-indisponivel" className="homolog-cta__aviso">
            A homologação pelo servidor ainda não está habilitada neste ambiente.
          </p>
        )}
      </div>

      <Modal
        isOpen={confirmando}
        onClose={() => !homologando && setConfirmando(false)}
        title="Confirmar homologação"
        subtitle={`Protocolo ${identificacao.protocolo || '—'}`}
      >
        <p className="homolog-confirmacao__texto">
          Depois de homologado, o laudo fica disponível para o cliente e os dados de bancada não podem mais ser editados.
          Deseja continuar?
        </p>
        <div className="form-actions">
          <Button variant="ghost" onClick={() => setConfirmando(false)} disabled={homologando}>
            Cancelar
          </Button>
          <Button variant="primary" onClick={() => void confirmar()} disabled={homologando}>
            {homologando ? 'Homologando...' : 'Homologar laudo'}
          </Button>
        </div>
      </Modal>
    </div>
  );
}