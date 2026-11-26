"""Treinamento supervis. de Árvore de Decisão: 70/15/15 estratificados.
A separação por linhas pressupõe que o coletor NÃO tenha salvo cenas repetidas.
"""
from pathlib import Path
import pandas as pd
import joblib
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from sklearn.model_selection import train_test_split
from sklearn.tree import DecisionTreeClassifier, plot_tree
from sklearn.metrics import classification_report, accuracy_score, ConfusionMatrixDisplay
from cv_features import FEATURES,carregar_config,config_visao

root=Path(__file__).resolve().parent.parent
caminho=root/'dados'/'dados_cruzamento.csv'
if not caminho.exists():raise SystemExit('CSV ausente: execute python coletar_dados.py antes.')
df=pd.read_csv(caminho)
if any(c not in df.columns for c in FEATURES+['classe']):
    raise SystemExit('CSV não tem todas as colunas exigidas.')
df=df.dropna(subset=FEATURES+['classe']).copy()
df=df[df.classe.isin(['A','B','E'])]
print('AMOSTRAS POR CLASSE:\n',df['classe'].value_counts())
if set(df.classe.unique()) != {'A','B','E'} or df.classe.value_counts().min()<12:
    raise SystemExit('Colete mais exemplos variados de A, B e E (mínimo didático: 12 por classe).')
X=df[FEATURES];y=df['classe']
X_treino,X_tmp,y_treino,y_tmp=train_test_split(X,y,test_size=.30,random_state=42,stratify=y)
X_val,X_teste,y_val,y_teste=train_test_split(X_tmp,y_tmp,test_size=.5,random_state=42,stratify=y_tmp)
modelo=DecisionTreeClassifier(max_depth=4,min_samples_leaf=3,class_weight='balanced',random_state=42)
modelo.fit(X_treino,y_treino)
print(f'DIVISÃO: treino={len(X_treino)}, validação={len(X_val)}, teste={len(X_teste)}')
print('\nVALIDAÇÃO:\n',classification_report(y_val,modelo.predict(X_val),zero_division=0))
print('\nTESTE FINAL (não ajustar parâmetros depois):')
previsao=modelo.predict(X_teste)
print('Acurácia:',round(accuracy_score(y_teste,previsao),4))
print(classification_report(y_teste,previsao,zero_division=0))
pasta=root/'resultados'; pasta.mkdir(exist_ok=True)
fig,ax=plt.subplots(figsize=(6,5))
ConfusionMatrixDisplay.from_predictions(y_teste,previsao,labels=['A','B','E'],ax=ax,cmap='Blues')
ax.set_title('Matriz de confusão - teste final')
fig.tight_layout();fig.savefig(pasta/'matriz_confusao.png',dpi=150);plt.close(fig)
fig,ax=plt.subplots(figsize=(14,8))
plot_tree(modelo,feature_names=FEATURES,class_names=modelo.classes_,filled=True,rounded=True,fontsize=8,ax=ax)
fig.tight_layout();fig.savefig(pasta/'arvore_decisao.png',dpi=180);plt.close(fig)
(root/'modelo').mkdir(exist_ok=True)
joblib.dump({'modelo':modelo,'features':FEATURES,
            'config_visao':config_visao(carregar_config())},root/'modelo'/'modelo_arvore.joblib')
print('Modelo salvo; mantenha config.json e webcam/posição iguais no uso real.')
