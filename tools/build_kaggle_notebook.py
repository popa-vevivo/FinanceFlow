"""Generate the offline Kaggle notebook from exactly the app's model and demo data."""
import argparse
import json
from pathlib import Path


def make_notebook(root):
    def markdown(source):
        return {'cell_type':'markdown','metadata':{},'source':source.splitlines(keepends=True)}
    def code(source):
        return {'cell_type':'code','metadata':{},'execution_count':None,
                'outputs':[],'source':source.splitlines(keepends=True)}
    cells = [
        markdown('''# FinanceFlow · категории расходов

Блокнот обучает небольшую модель подсказок категорий для FinanceFlow.
В примерах **только вымышленные заметки** на русском, узбекском, английском,
испанском и немецком языках. Доходы, суммы и личные операции не загружаются.

Для запуска достаточно Python на CPU. GPU, интернет, установка библиотек,
ключи API и платные сервисы не нужны. Исходники хранятся в
[FinanceFlow на GitHub](https://github.com/popa-vevivo/FinanceFlow).

Запусти все ячейки сверху вниз. Полученный `category-model.json` можно загрузить
в FinanceFlow через **Настройки → Подсказки категорий → Загрузить модель из Kaggle**.
Модель даёт только подсказки: категорию перед сохранением выбирает пользователь.
'''),
        markdown('''## 1. Общий код модели

Эта ячейка автоматически собрана из `financeflow/ml/model.py`.
В приложении используется тот же алгоритм; артефакт содержит JSON-счётчики,
а не исполняемый код или pickle. Новые ноутбуки собираются командой
`python tools/build_kaggle_notebook.py`.
'''),
        code((root/'financeflow/ml/model.py').read_text(encoding='utf-8')),
        markdown('''## 2. Учебные примеры

Данные ниже созданы для демонстрации работы связи. Это не банковская выборка.
Их можно дополнить вручную: поля `category`, `language`, `note`.
Список категорий фиксирован: `food`, `transport`, `housing`, `entertainment`,
`health`, `other`. Не удаляйте все примеры какой-либо категории.
'''),
        code((root/'financeflow/ml/demo_data.py').read_text(encoding='utf-8')),
        markdown('''## 3. Отдельная проверочная выборка

В каждой паре «язык + категория» один пример оставляем для проверки,
остальные используем для обучения. Проверочные строки не входят в обучение
этого эксперимента. После оценки финальная модель обучается на всех примерах.

Модель может отказаться от подсказки. Отчёт отдельно показывает покрытие и
точность среди выданных подсказок. Это проверка на маленьких искусственных
данных; она не измеряет качество на ваших настоящих расходах.
'''),
        code('''from collections import defaultdict
import csv
import json
from pathlib import Path
import random

grouped = defaultdict(list)
for row in DEMO_EXAMPLES:
    grouped[(row['category'], row['language'])].append(row)
rng = random.Random(42)
training, evaluation = [], []
for group in sorted(grouped):
    rows = grouped[group][:]
    rng.shuffle(rows)
    evaluation.append(rows[0])
    training.extend(rows[1:])
assert not ({' '.join(tokens(row['note'])) for row in training}
            & {' '.join(tokens(row['note'])) for row in evaluation})
test_model = CategoryModel(train(training))
results = []
for row in evaluation:
    guess = test_model.predict(row['note'])
    results.append({**row, 'prediction':guess.category if guess else '',
                    'correct':bool(guess and guess.category == row['category'])})
suggested = sum(bool(row['prediction']) for row in results)
correct = sum(row['correct'] for row in results)
metrics = {
    'dataset':'synthetic-demo',
    'training_examples':len(training),
    'evaluation_examples':len(evaluation),
    'suggested':suggested,
    'abstained':len(evaluation)-suggested,
    'coverage':suggested/len(evaluation),
    'accuracy_on_suggestions':correct/suggested if suggested else None,
    'correct_fraction_of_all_examples':correct/len(evaluation),
    'limitation':'Small invented examples; not a real-world accuracy estimate.',
}
print(json.dumps(metrics,ensure_ascii=False,indent=2))
'''),
        markdown('''## 4. Финальная модель и файлы

Скачайте `category-model.json` из файлов результатов блокнота. `metrics.json`
и `evaluation.csv` нужны, чтобы видеть ограничения проверки.
Для работы приложения нужен только файл модели.
'''),
        code('''output = Path('/kaggle/working') if Path('/kaggle/working').is_dir() else Path.cwd()/'financeflow-kaggle-output'
output.mkdir(parents=True,exist_ok=True)
final_model = CategoryModel(train(DEMO_EXAMPLES))
(output/'category-model.json').write_text(json.dumps(final_model.data,ensure_ascii=False,indent=2),encoding='utf-8')
(output/'metrics.json').write_text(json.dumps(metrics,ensure_ascii=False,indent=2),encoding='utf-8')
with (output/'evaluation.csv').open('w',newline='',encoding='utf-8-sig') as stream:
    writer = csv.DictWriter(stream,fieldnames=['category','language','note','prediction','correct'])
    writer.writeheader()
    writer.writerows(results)
for name in ('category-model.json','metrics.json','evaluation.csv'):
    print(output/name)
'''),
        markdown('''## 5. Пример работы и возврат в FinanceFlow

В приложении откройте настройки и загрузите `category-model.json`.
В новой операции расхода введите заметку, например «такси домой».
Нажмите на предложенную категорию, если она подходит. До нажатия
выбранная категория не меняется; сумму и дату модель не трогает.

В настройках можно отключить подсказки или вернуть учебную модель.
Работа на вашем устройстве не зависит от доступности Kaggle.
'''),
        code('''for note in ('такси домой','молоко и хлеб','лекарства в аптеке','cinema tickets','qon tahlili','Wohnungsmiete','xyzzy quux'):
    guess = final_model.predict(note)
    print(f"{note} -> {guess.category if guess else 'нет подсказки'}")
'''),
    ]
    for index,cell in enumerate(cells):
        cell['id'] = f'financeflow-{index:02d}'
    return {'nbformat':4,'nbformat_minor':5,
            'metadata':{'kernelspec':{'display_name':'Python 3','language':'python','name':'python3'},
                        'language_info':{'name':'python'},
                        'kaggle':{'isGpuEnabled':False,'isInternetEnabled':False}},
            'cells':cells}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check',action='store_true')
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[1]
    path = root/'notebooks/FinanceFlow_Kaggle.ipynb'
    source = json.dumps(make_notebook(root),ensure_ascii=False,indent=1)+'\n'
    if args.check:
        if not path.exists() or path.read_text(encoding='utf-8')!=source:
            raise SystemExit('Notebook is out of date. Run python tools/build_kaggle_notebook.py')
        print('Notebook matches model code and demo data')
    else:
        path.parent.mkdir(exist_ok=True)
        path.write_text(source,encoding='utf-8')
        print(path)


if __name__=='__main__':
    main()
