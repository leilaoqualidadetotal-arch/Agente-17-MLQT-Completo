import React, { useState, useEffect } from 'react';
import { ArrowLeft, Globe, Download, Loader2, MapPin, TrendingUp, ShoppingCart, Target, Clock } from 'lucide-react';

const BACKEND_URL = process.env.REACT_APP_BACKEND_URL || '';

export function DossierView({ profile, onBack, onEnrich }) {
  const [enriching, setEnriching] = useState(false);
  const [downloading, setDownloading] = useState(false);
  const [activeEdition, setActiveEdition] = useState(null);
  const d = profile.dossier_data || {};
  const identity = d.identity || d.identification || {};
  const oh = d.overall_history || {};
  const editions = d.editions || {};
  const comp = d.comparative_analysis || {};
  const wp = d.web_profile;
  const sa = d.strategic_analysis || {};
  const changelog = d.changelog || [];
  const status = d.dossier_status || 'incompleto';

  const editionKeys = Object.keys(editions).sort((a, b) => parseInt(a) - parseInt(b));

  useEffect(() => {
    if (editionKeys.length > 0 && !activeEdition) setActiveEdition(editionKeys[editionKeys.length - 1]);
  }, [editionKeys, activeEdition]);

  const handleEnrich = async () => { setEnriching(true); await onEnrich(profile.id); setEnriching(false); };
  const handleDownloadPdf = async () => {
    setDownloading(true);
    try {
      const res = await fetch(`${BACKEND_URL}/api/profiles/${profile.id}/pdf`);
      const blob = await res.blob();
      const url = window.URL.createObjectURL(blob);
      const a = document.createElement('a'); a.href = url;
      a.download = `Dossie_${profile.full_name.replace(/ /g, '_')}.pdf`;
      document.body.appendChild(a); a.click(); a.remove();
      window.URL.revokeObjectURL(url);
    } catch (e) {}
    setDownloading(false);
  };

  const fmt = (v) => `R$ ${(v || 0).toLocaleString('pt-BR')}`;
  const statusColors = { incompleto: '#ef5350', parcial: '#ffa726', enriquecido: '#66bb6a', consolidado: '#42a5f5', pronto: '#26c6da' };
  const currentEd = activeEdition ? editions[activeEdition] : null;

  return (
    <div className="dossier-view" data-testid="dossier-view">
      <div className="dossier-header">
        <button className="dossier-back" onClick={onBack} data-testid="dossier-back">
          <ArrowLeft size={16} /> Voltar
        </button>
        <div className="dossier-title-area">
          <div className="dossier-avatar">
            {profile.full_name.split(' ').map(w => w[0]).filter(Boolean).slice(0, 2).join('').toUpperCase()}
          </div>
          <div>
            <h2 className="dossier-name" data-testid="dossier-name">{profile.full_name}</h2>
            <div style={{display:'flex',gap:8,alignItems:'center',flexWrap:'wrap'}}>
              <span className="dossier-role">{identity.segment || identity.role || 'Comprador'}</span>
              <span className="status-badge" style={{background: statusColors[status] || '#666', color: '#fff'}} data-testid="dossier-status">{status.toUpperCase()}</span>
              {oh.recurrence_level && oh.recurrence_level !== 'novo' && (
                <span className="recurrence-badge">{oh.recurrence_level.toUpperCase()}</span>
              )}
            </div>
          </div>
        </div>
        <div style={{display:'flex',gap:8,flexWrap:'wrap'}}>
          <button className="enrich-btn" onClick={handleEnrich} disabled={enriching} data-testid="enrich-btn">
            {enriching ? <Loader2 size={14} className="spin" /> : <Globe size={14} />}
            {enriching ? 'Pesquisando...' : 'Enriquecer Web'}
          </button>
          <button className="enrich-btn pdf-btn" onClick={handleDownloadPdf} disabled={downloading} data-testid="download-pdf-btn">
            {downloading ? <Loader2 size={14} className="spin" /> : <Download size={14} />}
            {downloading ? 'Gerando...' : 'PDF'}
          </button>
        </div>
      </div>

      <div className="dossier-grid">
        <div className="dossier-card" data-testid="card-identity">
          <div className="card-header"><MapPin size={15} /> Identidade Consolidada</div>
          <div className="card-body">
            {identity.buyer_type && identity.buyer_type !== 'pessoa' && (
              <div className="card-row"><span className="card-label">Tipo</span><span className="buyer-type-badge">{identity.buyer_type === 'fazenda' ? 'Fazenda/Propriedade' : 'Empresa Agropecuaria'}</span></div>
            )}
            {identity.aliases?.length > 0 && <div className="card-row"><span className="card-label">Aliases</span><span>{identity.aliases.join(', ')}</span></div>}
            {identity.city && <div className="card-row"><span className="card-label">Cidade</span><span>{identity.city}{identity.state ? ` - ${identity.state}` : ''}</span></div>}
            {identity.companies?.length > 0 && <div className="card-row"><span className="card-label">Empresas</span><span>{identity.companies.join(', ')}</span></div>}
            {identity.farms?.length > 0 && <div className="card-row"><span className="card-label">Fazendas</span><span>{identity.farms.join(', ')}</span></div>}
            {identity.destination_farms?.length > 0 && <div className="card-row"><span className="card-label">Fazendas Destino</span><span>{identity.destination_farms.join(', ')}</span></div>}
            {identity.economic_group && <div className="card-row"><span className="card-label">Grupo</span><span>{identity.economic_group}</span></div>}
            {identity.owner_name && <div className="card-row"><span className="card-label">Proprietario</span><span>{identity.owner_name}</span></div>}
            {!identity.city && !identity.companies?.length && !identity.farms?.length && !identity.destination_farms?.length && <span className="card-empty">Dados pendentes de enriquecimento</span>}
          </div>
        </div>

        <div className="dossier-card" data-testid="card-history">
          <div className="card-header"><TrendingUp size={15} /> Historico Geral</div>
          <div className="card-body">
            <div className="stats-row">
              <div className="stat-box"><span className="stat-value">{fmt(oh.total_invested_all_time)}</span><span className="stat-label">Total Historico</span></div>
              <div className="stat-box"><span className="stat-value">{oh.total_lots_all_time || 0}</span><span className="stat-label">Lotes Total</span></div>
              <div className="stat-box"><span className="stat-value">{oh.total_animals_all_time || 0}</span><span className="stat-label">Animais Total</span></div>
              <div className="stat-box"><span className="stat-value">{(oh.editions_participated || []).length}</span><span className="stat-label">Edicoes</span></div>
            </div>
            {oh.editions_participated?.length > 0 && (
              <div className="card-row" style={{marginTop:10}}><span className="card-label">Participou</span>
                <div className="breed-tags">{oh.editions_participated.map(e => <span key={e} className="breed-tag">{e}a Ed.</span>)}</div>
              </div>
            )}
          </div>
        </div>

        {editionKeys.length > 0 && (
          <div className="dossier-card wide" data-testid="card-editions">
            <div className="card-header"><ShoppingCart size={15} /> Compras por Edicao</div>
            <div className="edition-tabs">
              {editionKeys.map(ek => (
                <button key={ek} className={`edition-tab ${activeEdition === ek ? 'active' : ''}`}
                  onClick={() => setActiveEdition(ek)} data-testid={`edition-tab-${ek}`}>
                  {ek}a Edicao
                </button>
              ))}
            </div>
            {currentEd && (
              <div className="card-body">
                <div className="stats-row" style={{marginBottom:10}}>
                  <div className="stat-box"><span className="stat-value">{fmt(currentEd.total_invested)}</span><span className="stat-label">Investido</span></div>
                  <div className="stat-box"><span className="stat-value">{currentEd.total_lots || 0}</span><span className="stat-label">Lotes</span></div>
                  <div className="stat-box"><span className="stat-value">{currentEd.total_animals || 0}</span><span className="stat-label">Animais</span></div>
                  <div className="stat-box"><span className="stat-value">{fmt(currentEd.avg_price_per_animal)}</span><span className="stat-label">Media/Animal</span></div>
                </div>
                {currentEd.preferred_breeds?.length > 0 && (
                  <div className="card-row"><span className="card-label">Racas</span>
                    <div className="breed-tags">{currentEd.preferred_breeds.map((b, i) => <span key={i} className="breed-tag">{b}</span>)}</div>
                  </div>
                )}
                {currentEd.lots?.length > 0 && (
                  <div className="lots-table-wrap">
                    <table className="lots-table">
                      <thead><tr><th>Lote</th><th>Qtd</th><th>Raca</th><th>Sexo</th><th>Peso</th><th>R$/cab</th><th>Total</th><th>Origem</th></tr></thead>
                      <tbody>
                        {currentEd.lots.map((lot, i) => {
                          const qty = lot.quantity || lot.qty || 0;
                          const total = lot.total_value || lot.total || 0;
                          const perAnimal = lot.price_per_animal || (qty > 0 ? Math.round(total / qty) : 0);
                          const peso = lot.weight_at ? `${lot.weight_at}@` : lot.weight_kg ? `${lot.weight_kg}kg` : '-';
                          return (
                            <tr key={i}>
                              <td className="lot-num">{lot.lot_number || lot.lot}</td>
                              <td>{qty}</td>
                              <td>{lot.breed}</td>
                              <td>{lot.sex || '-'}</td>
                              <td>{peso}</td>
                              <td>{fmt(perAnimal)}</td>
                              <td className="lot-total">{fmt(total)}</td>
                              <td className="lot-origin">{lot.origin_farm || '-'}</td>
                            </tr>
                          );
                        })}
                      </tbody>
                    </table>
                  </div>
                )}
                {currentEd.notes && <p className="card-notes" style={{marginTop:8}}>{currentEd.notes}</p>}
                {currentEd.awards?.length > 0 && (
                  <div style={{marginTop:8}}>{currentEd.awards.map((a, i) => <div key={i} className="award-item">{a}</div>)}</div>
                )}
              </div>
            )}
          </div>
        )}

        {editionKeys.length >= 2 && (
          <div className="dossier-card wide" data-testid="card-comparative">
            <div className="card-header"><TrendingUp size={15} /> Comparativo entre Edicoes</div>
            <div className="card-body">
              {comp.investment_trend && <div className="card-row"><span className="card-label">Investimento</span><span>{comp.investment_trend}</span></div>}
              {comp.volume_trend && <div className="card-row"><span className="card-label">Volume</span><span>{comp.volume_trend}</span></div>}
              {comp.breed_preference_changes && <div className="card-row"><span className="card-label">Racas</span><span>{comp.breed_preference_changes}</span></div>}
              {comp.behavior_changes && <div className="card-row"><span className="card-label">Comportamento</span><span>{comp.behavior_changes}</span></div>}
              {!comp.investment_trend && !comp.volume_trend && <span className="card-empty">Analise comparativa sera gerada com mais edicoes</span>}
            </div>
          </div>
        )}

        <div className="dossier-card" data-testid="card-strategic">
          <div className="card-header"><Target size={15} /> Analise Estrategica</div>
          <div className="card-body">
            {sa.commercial_potential && <div className="card-row"><span className="card-label">Potencial</span><span>{sa.commercial_potential}</span></div>}
            {sa.relevance && <div className="card-row"><span className="card-label">Relevancia</span><span>{sa.relevance}</span></div>}
            {sa.approach_opportunities && <div className="card-row"><span className="card-label">Oportunidades</span><span>{sa.approach_opportunities}</span></div>}
            {sa.information_gaps?.length > 0 && (
              <div style={{marginTop:8}}>
                <span className="card-label" style={{display:'block',marginBottom:4}}>Lacunas</span>
                {sa.information_gaps.map((g, i) => <div key={i} className="gap-item">{g}</div>)}
              </div>
            )}
          </div>
        </div>

        <div className="dossier-card" data-testid="card-web">
          <div className="card-header"><Globe size={15} /> Presenca Digital {wp && <span className="enriched-badge">{wp.total_sources} fontes</span>}</div>
          <div className="card-body">
            {!wp ? (
              <div className="card-empty">Clique em "Enriquecer Web" para buscar informacoes online.</div>
            ) : (
              <>
                {wp.web_results?.slice(0, 8).map((r, i) => (
                  <div key={i} className="web-result">
                    <a href={r.url} target="_blank" rel="noreferrer" className="web-result-title">{r.title}</a>
                    <p className="web-result-content">{r.content}</p>
                  </div>
                ))}
                <div className="enriched-at">Ultimo enriquecimento: {new Date(wp.last_enriched).toLocaleString('pt-BR')}</div>
              </>
            )}
          </div>
        </div>

        {changelog.length > 0 && (
          <div className="dossier-card wide" data-testid="card-changelog">
            <div className="card-header"><Clock size={15} /> Historico de Alteracoes</div>
            <div className="card-body">
              {changelog.slice(-10).reverse().map((c, i) => (
                <div key={i} className="changelog-item">
                  <span className="changelog-date">{c.date}</span>
                  <span className="changelog-action">{c.action}</span>
                  <span className="changelog-details">{c.details}</span>
                </div>
              ))}
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
