# ReconKit

Ledger ilə bank çıxarışını uyğunlaşdıran (reconciliation) kiçik Python kitabxanası və komanda sətri aləti.

- Heç bir xarici asılılıq yoxdur (yalnız standart kitabxana)
- Pul `Decimal` ilə, `float` heç vaxt
- Hər uyğunluğun **səbəbi və etibar skoru** var (auditor "niyə?" deyə soruşanda cavab hazırdır)
- Qeyri-müəyyən hallarda təxmin etmir, uyğunlaşdırmır (səhv uyğunluq itkin sətirdən təhlükəlidir)

## Quraşdırma

```bat
uv add reconkit
```

## CLI

```bat
python -m reconkit run ledger.csv statement.csv --tolerance 0.05 --out hesabat
```

| Seçim | Mənası |
|---|---|
| `--tolerance 0.05` | Məbləğ tolerantlığı (verilməsə, yalnız dəqiq qaydalar işləyir) |
| `--days 2` | Tarix pəncərəsi |
| `--invert-statement` | Çıxarışın istiqamətini çevir (nostro/vostro) |
| `--delimiter ";"` | CSV ayırıcısı |
| `--decimal-separator ","` | Onluq işarə |
| `--date-format "%d.%m.%Y"` | Tarix formatı |
| `--currency AZN` | CSV-də valyuta sütunu yoxdursa |

Çıxış kodları: `0` hamısı uyğun, `1` break var, `2` xəta.

## Python API

```python
from reconkit import (
    AmountAndDate, AmountTolerance, ExactReference, Reconciler, load_csv,
)

ledger = load_csv("ledger.csv", id_prefix="L-")
statement = load_csv("statement.csv", id_prefix="S-")

result = Reconciler(
    [ExactReference(), AmountAndDate(day_window=2), AmountTolerance("0.05")]
).run(ledger, statement)

print(result.summary)
result.to_json("result.json")
result.breaks_to_csv("breaks.csv")
```

## Qaydalar

Qaydalar sırayla işləyir, ən dəqiqi birinci olmalıdır.

| Qayda | Nəyi uyğunlaşdırır | Etibar |
|---|---|---|
| `ExactReference` | reference + məbləğ + valyuta + istiqamət | 1.0 |
| `AmountAndDate` | məbləğ + valyuta + istiqamət + tarix pəncərəsi | ≤ 0.9 |
| `AmountTolerance` | məbləğ fərqi limit daxilində + tarix pəncərəsi | ≤ 0.7 |

Öz qaydanızı yazmaq üçün `Rule` sinfindən törəyin və `find_match` metodunu həyata keçirin.

## Məhdudiyyətlər

- 1-ə-çox və çox-a-1 uyğunlaşdırma hələ yoxdur
- Tolerantlıq mütləq məbləğdir (faizlə deyil)
- MT940 / CAMT.053 formatları dəstəklənmir, yalnız CSV
- İstehsalda istifadədən əvvəl öz məlumatınızla ciddi yoxlayın

## Təhlükəsizlik

- CSV hesabatlarında formula injection-a qarşı (`=`, `+`, `-`, `@` ilə başlayan mətn sahələri) müdafiə var
- Giriş CSV-lərində `NaN`, `Infinity` və təkrarlanan id rədd edilir

## İnkişaf

```bat
uv sync
uv run python -m pytest
uv run python -m ruff check .
```