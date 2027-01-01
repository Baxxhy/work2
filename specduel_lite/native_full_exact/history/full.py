from replay import *
def ids(g):return [i for i in X if group[i]==g and not (root/'logs'/f'{i}.txt').exists()]
def single(g,cmd):return [('base'+str(g),ids(g),cmd)]
plans={
53:[('mpl3',[53,54,55],f2p(53))],
207:[('shell',[207,210],"tests/cli/run/test_run.py -k ignore_error"),('buildtarget',[212],"tests/project/test_config.py -k TestBuild"),('matrix',[220],"tests/project/test_config.py -k 'test_default_undefined or test_matrix_not_table or test_matrix_multiple'"),('envfind',[223,224],'tests/cli/env/test_find.py -k test_single'),('install',[230,232,233],"tests/cli/env/test_create.py -k 'pre_install or post_install'"),('template',[247],"tests/cli/new/test_new.py -k test_default")],
1:single(1,f2p(1)),16:single(16,"astropy/cosmology/_src/tests/test_core.py -k 'name or equal'"),
22:single(22,"astropy/io/fits/tests/test_header.py -k 'card or insert or contains or update or get'"),
29:[('units',[29,30,31,32],"astropy/units/tests/test_units.py -k 'pickle or enabled'"),('cosmo',[34,35,36,37],f2p(29))],
38:[('vo',[38,39],"astropy/io/votable/tests/test_table.py -k 'table or ucd'"),('addcol',[40,41,42,43],"astropy/table/tests/test_table.py -k 'add_column or add_duplicate or insert or copy'")],
44:single(44,"astropy/io/fits/tests/test_header.py -k 'header_count or keyword_normalization or append or fitsheader or insert'"),
104:single(104,f2p(104)+" -k 'legend or html or layout or pair or share or label or limit or on_ or add or scale'"),128:single(128,f2p(128)+" -k 'KDE or Histogram'"),
132:single(132,f2p(132)),136:single(136,"pandas/tests/frame/indexing/test_setitem.py -k 'datetime or datetimelike'"),
139:[('ax',[139,140,142,153,154,155,156,157,159],"pandas/tests/reshape/concat/test_sort.py pandas/tests/reshape/concat/test_dataframe.py"),('mrg',[146,148,149,150],"pandas/tests/reshape/merge/test_merge_cross.py pandas/tests/reshape/merge/test_merge.py -k 'cross or suffix or validate'"),('astype',[160,161,162,163],"pandas/tests/series/methods/test_astype.py -k 'errors or ignore or invalid'")],
164:[('fields2',[165,166,169],f2p(164)),('arrow2',[172,173,174,175,177,178],"pandas/tests/extension/test_arrow.py -k 'dtype and (int32 or numpy)'")],
179:single(179,'tests/test_computed_fields.py tests/test_deprecated_fields.py'),193:single(193,f2p(193)),201:single(201,f2p(201)),
248:single(248,f2p(248)+" -k match"),250:single(250,f2p(250)),
253:single(253,f2p(253)),263:single(263,f2p(263)),276:single(276,f2p(276)),284:single(284,f2p(284)),288:single(288,f2p(288))}
if __name__=='__main__':
 (root/'plans.json').write_text(json.dumps(plans))
 with cf.ThreadPoolExecutor(6) as pool:list(pool.map(lambda g:runjob(g,plans[g]),plans))
