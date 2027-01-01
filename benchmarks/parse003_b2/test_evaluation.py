import unittest,copy
from evaluate import assess
def ref(id='x',row='a',model=1,coef='-0.088',stat='-13.12',panel='A',page=1):
    return dict(id=id,kind='table' if coef is not None else 'blank',page=page,table='I',panel=panel,group='',row=row,model=model,column=f'Model {model}',coefficient=coef,stars='***' if coef else '',statistic=stat,statistic_type='t-statistic')
def pred(r):
    return dict(pages=[r['page']],table=r['table'],panel=r['panel'],group=r['group'],row=r['row'],model=r['model'],column_index=r['model'],header_path=[],coefficient=r['coefficient'],stars=r['stars'],statistic=r['statistic'],statistic_type=r['statistic_type'],status='observed' if r['coefficient'] else 'intentional_blank')
class NegativeControls(unittest.TestCase):
    def setUp(self):self.r=ref();self.c=pred(self.r)
    def mutate(self,**kwargs):
        c=dict(self.c,**kwargs);self.assertFalse(assess([self.r],[c])[0]['complete'])
    def test_correct(self):self.assertTrue(assess([self.r],[self.c])[0]['complete'])
    def test_swap_columns(self):self.mutate(model=2,column_index=2)
    def test_swap_rows(self):self.mutate(row='b')
    def test_sign(self):self.mutate(coefficient='0.088')
    def test_decimal(self):self.mutate(coefficient='-0.88')
    def test_stars(self):self.mutate(stars='**')
    def test_statistic(self):self.mutate(statistic='-13.72')
    def test_duplicate(self):
        r2=ref(id='y',model=2);self.assertEqual(sum(x['complete'] for x in assess([self.r,r2],[self.c])),1)
    def test_removed_blank(self):
        r=ref(coef=None,stat=None);self.assertFalse(assess([r],[])[0]['complete']);self.assertTrue(assess([r],[pred(r)])[0]['complete'])
    def test_shifted_sparse(self):
        r=ref(coef=None,stat=None,model=2);c=pred(r);c['coefficient']='-0.088';c['status']='observed';self.assertFalse(assess([r],[c])[0]['complete'])
    def test_merged_columns(self):self.mutate(column_index=2)
    def test_panel(self):self.mutate(panel='B')
    def test_page(self):self.mutate(pages=[2])
    def test_missing_vs_wrong(self):
        self.assertEqual(assess([self.r],[])[0]['classification'],'unresolved')
        self.assertEqual(assess([self.r],[dict(self.c,coefficient='0.088')])[0]['classification'],'incorrect')
if __name__=='__main__':unittest.main()
