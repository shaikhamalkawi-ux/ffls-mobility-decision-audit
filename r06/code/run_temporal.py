from run_labelled import *
name='GB-2026';df,dat,meta=eval_case(name,'energy')
base=json.loads((OUT/'r06_energy_metadata.json').read_text())[0]
# Certify unchanged fitting/selection/calibration under extension; test score counts differ.
for k in ['selected','sigma_selected','A','profile_scales','total_relative_scale','HGB_scale']:
 assert np.allclose(meta[k],base[k]) if not isinstance(meta[k],str) else meta[k]==base[k]
df.to_csv(OUT/'r06_temporal_intervals.csv',index=False);dat.to_csv(OUT/'r06_temporal_totals.csv',index=False);(OUT/'r06_temporal_metadata.json').write_text(json.dumps(meta,indent=2))
s,md=run(name,'energy',meta);s.to_csv(OUT/'r06_temporal_labelled_intervals.csv',index=False);(OUT/'r06_temporal_labelled_metadata.json').write_text(json.dumps(md,indent=2))
