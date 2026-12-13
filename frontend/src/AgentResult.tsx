import React, { useState } from 'react';
import { Check, Download, ListChecks } from 'lucide-react';
import type { AgentReport, CellChange } from './assistant';

export type Approval = { stamp: string; cells?: CellChange[] };
type Props = {
  report: AgentReport;
  downloaded?: boolean;
  approval?: Approval;
  onBusy: (busy: boolean) => void;
  onFinish: (message: string, applied: boolean, undoCells?: string) => void;
};

export function AgentResult({ report, approval, onBusy, onFinish, downloaded: initialDownload }: Props) {
  const [selected, select] = useState<string[]>([]);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');
  const [downloaded, setDownloaded] = useState(!!initialDownload);
  const points = report.points ?? [];
  const cells = approval?.cells ?? [];
  const plot = window.figurecheckPlot;
  const actions = approval && plot;
  async function run(action: 'download' | 'cells' | 'exclude') {
    if (!approval || !plot || busy) return;
    setBusy(true);
    onBusy(true);
    setError('');
    try {
      if (approval.stamp !== plot.stamp()) throw new Error('The graph or table changed. Run the analysis again.');
      if (action === 'download' && report.export) {
        await plot.download(report.export);
        setDownloaded(true);
      } else if (action === 'cells' && cells.length && window.figurecheckCells) {
        const receipt = await window.figurecheckCells.commit(cells);
        onFinish('Updated ' + cells.map(c => c.address).join(', ') + '.', true, receipt);
      } else if (action === 'exclude' && report.canExclude && selected.length) {
        const { revision, stamp } = await plot.prepare(false);
        if (approval.stamp !== stamp) throw new Error('Data changed. Check the new fit first.');
        await plot.apply({}, revision, new AbortController().signal, selected);
        onFinish('Excluded ' + selected.length + (selected.length === 1 ? ' point' : ' points') +
          ' from the fit. Original measurements are unchanged.', true);
      }
    } catch (e) {
      setError(e instanceof Error ? e.message : 'Action failed.');
    } finally { setBusy(false); onBusy(false); }
  }
  if (!report.steps.length && !report.export) return null;
  const headline = report.steps.find(s=>s.name==='FigureCheck calculation') ??
    report.steps.find(s=>s.name.includes('independent Y samples') || s.name.includes('matched rows') || s.name.includes('Gradient limits')) ??
    report.steps.find(s=>s.name.startsWith('Verify ')) ?? report.steps.find(s=>s.name==='Summarize data');
  return <section className="agent-result" aria-label="FigureCheck results">
    {headline && <div className="help-metric"><b>{headline.name.replace(/^Verify /, 'Checked fit: ')}</b>{headline.detail}</div>}
    {report.steps.length > 0 && <details className="agent-details">
      <summary><ListChecks size={17}/>Calculation details</summary>
      {report.steps.map((item, i) => <div className="agent-step" key={i}>
        <Check size={15} aria-hidden/><div><b>{item.name}</b><div>{item.detail}</div></div>
      </div>)}
    </details>}
    {!!report.scores?.length && <table aria-label="Fit comparison">
      <thead><tr><th>Model</th><th>Validation RMSE</th></tr></thead>
      <tbody>{report.scores.map(s => <tr key={s.label}><td>{s.label}</td><td>{Number(s.rmse.toPrecision(5))}</td></tr>)}</tbody>
    </table>}
    {!!report.scores?.length && <small>Lower validation RMSE means smaller prediction errors on held-out points. It does not prove a model is correct.</small>}
    {!!points.length && <fieldset>
      <legend>{actions && report.canExclude ? 'Exclude from fit only' : 'Potential outliers'}</legend>
      <div className="agent-list">{points.map(({ row, position, x, y }) => <label key={row}>
        {actions && report.canExclude && <input type="checkbox" disabled={busy} checked={selected.includes(row)}
          onChange={e => select(e.target.checked ? [...selected, row] : selected.filter(r => r !== row))}/>}
        Row {position} · x = {x}, y = {y}
      </label>)}</div>
      {actions && report.canExclude && <>
        <button type="button" disabled={busy || !selected.length} onClick={() => run('exclude')}>
          Exclude selected ({selected.length})
        </button>
        <button type="button" disabled={busy} onClick={() => onFinish('Kept all points.', false)}>Keep all</button>
      </>}
    </fieldset>}
    {actions && !!cells.length && <fieldset>
      <legend>Review spreadsheet changes</legend>
      <div className="agent-list">{cells.map(c => <div key={c.address}>
        <b>{c.address}</b> · {c.before || 'Empty'} &rarr; {c.after}
      </div>)}</div>
      <button type="button" disabled={busy} onClick={() => run('cells')}>Apply {cells.length} cell {cells.length === 1 ? 'edit' : 'edits'}</button>
      <button type="button" disabled={busy} onClick={() => onFinish('Discarded cell edits.', false)}>Cancel</button>
    </fieldset>}
    {actions && report.export && <button type="button" className="agent-download" disabled={busy}
      onClick={() => run('download')}><Download size={16}/>{downloaded ? 'Download again' : 'Download ' + report.export}</button>}
    {error && <strong role="alert">{error}</strong>}
  </section>;
}
