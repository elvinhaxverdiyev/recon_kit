# ReconKit

**Python-based financial transaction reconciliation library and CLI.**

ReconKit is a Python library and command-line tool for reconciling accounting ledger transactions with bank statement transactions.

It compares two files (CSV or Excel), identifies matching and unmatched transactions, explains why transactions were matched, and generates JSON and CSV reports.

**Azərbaycan dilində**

ReconKit mühasibat uçotu sistemindəki əməliyyatlarla bank çıxarışındakı əməliyyatları uyğunlaşdırmaq üçün Python kitabxanası və komanda sətri alətidir.

İki faylı (CSV və ya Excel) müqayisə edir, uyğun və uyğun olmayan əməliyyatları müəyyənləşdirir, uyğunlaşdırmanın səbəbini izah edir və JSON və CSV hesabatları yaradır.

[![PyPI](https://img.shields.io/pypi/v/ledger-recon-kit)](https://pypi.org/project/ledger-recon-kit/)
[![Python](https://img.shields.io/badge/Python-3.15%2B-blue)](https://www.python.org/)
[![License](https://img.shields.io/badge/License-MIT-green)](LICENSE)

---

# English Documentation

## 1. What is ReconKit?

Financial reconciliation is the process of comparing transactions recorded in an accounting system with transactions reported by a bank.

For example, a company may have:
- An internal accounting ledger containing recorded payments.
- A bank statement containing actual bank transactions.

Although both sources should represent the same financial activity, their records may differ in transaction references, dates, descriptions, or amounts.

Manually comparing these records can be time-consuming.

**ReconKit automates this comparison process.**

It reads two files (CSV or Excel), applies configurable matching rules, identifies matched and unmatched transactions, and generates structured reports.

## 2. What does it do?

ReconKit provides:

- Automatic comparison of ledger and bank statement transactions.
- Exact reference-based matching, with case- and whitespace-insensitive comparison by default.
- Amount and date-based matching.
- Configurable amount tolerance.
- Configurable date matching window.
- Debit and credit direction handling.
- Optional statement direction inversion.
- Match confidence scores and explanations.
- Deterministic results: the outcome does not depend on the row order of the input files.
- JSON and CSV report generation.
- CSV and Excel (`.xlsx`, `.xlsm`) input support, with input validation and configurable input limits.

## 3. How does it work?

The reconciliation process follows these steps:

1. Load the ledger file (CSV or Excel).
2. Load the bank statement file (CSV or Excel).
3. Validate and convert file rows into transaction objects.
4. Apply matching rules in priority order.
5. Separate matched and unmatched transactions.
6. Generate JSON and CSV reports.

```text
       ledger.csv
           |
           v
    +--------------+
    |   ReconKit   |
    +--------------+
           ^
           |
     statement.csv
           |
           v
    +------------------+
    | Matching Rules   |
    +------------------+
           |
           v
    +------------------+
    | Reconciliation   |
    | Results          |
    +------------------+
           |
           v
    +------------------+
    | JSON / CSV       |
    | Reports          |
    +------------------+
```

## 4. Installation

ReconKit is available on PyPI.

### Requirements

- Python 3.15 or newer.
- pip or uv package manager.

Check your Python version:

```bash
python --version
```

### Install using pip

```bash
pip install ledger-recon-kit
```

To read Excel files (`.xlsx`, `.xlsm`), install the optional `excel` extra:

```bash
pip install "ledger-recon-kit[excel]"
```

### Install using uv

**Install as a standalone CLI tool**

```bash
uv tool install ledger-recon-kit
```

**Install inside an existing virtual environment**

```bash
uv pip install ledger-recon-kit
```

**Include Excel support**

Add the optional `excel` extra to either command:

```bash
uv tool install "ledger-recon-kit[excel]"
uv pip install "ledger-recon-kit[excel]"
```

### Verify installation

If you installed ReconKit into a Python environment:

```bash
python -c "import reconkit; print('ReconKit installed successfully')"
```

Check the command-line interface:

```bash
python -m reconkit --help
```

If you installed it using `uv tool install`, check the standalone command:

```bash
reconkit --help
```

**Package name:** `ledger-recon-kit`

**Python import name:** `reconkit`

## 5. CSV File Format

ReconKit requires two input files (CSV, or Excel as described below):

- `ledger.csv`
- `statement.csv`

Both files must contain the following required columns:

| Column | Required | Description |
|---|---|---|
| `date` | Yes | Transaction date |
| `amount` | Yes | Transaction amount |
| `id` | No | Transaction identifier |
| `currency` | No* | Transaction currency |
| `direction` | No | Debit or credit |
| `reference` | No | Transaction reference |
| `description` | No | Transaction description |

*If the currency column is missing, provide a default currency using `--currency`.*

### Example: ledger.csv

```csv
id,date,amount,currency,direction,reference,description
L001,2026-11-01,150.00,AZN,credit,REF001,Customer payment
L002,2026-11-02,250.00,AZN,debit,REF002,Office expenses
L003,2026-11-03,300.00,AZN,credit,REF003,Service payment
L004,2026-11-04,450.00,AZN,debit,REF004,Equipment purchase
```

### Example: statement.csv

```csv
id,date,amount,currency,direction,reference,description
B001,2026-11-01,150.00,AZN,credit,REF001,Incoming payment
B002,2026-11-02,250.00,AZN,debit,REF002,Office payment
B003,2026-11-04,300.00,AZN,credit,REF003,Service transaction
B004,2026-11-05,500.00,AZN,debit,REF005,Other transaction
```

### CSV validation rules

- Column names are case-insensitive when checking for duplicates, but expected field names must match the configured names.
- Required columns must exist.
- Duplicate transaction IDs are rejected.
- Missing or extra CSV cells are rejected.
- Empty rows are skipped.
- Amounts must be finite decimal numbers.
- Transaction amounts must be positive after loading.
- Currency values cannot be empty.
- Supported direction values include `debit`, `dr`, `d`, `credit`, `cr`, and `c`.
- If the direction column is missing, negative amounts are interpreted as debit and non-negative amounts as credit. The amount is then converted to its absolute value.
- If the ID column is missing or an ID is empty, an ID is generated automatically.
- CSV files are read using `utf-8-sig` encoding by default.

### Excel files (optional)

Instead of CSV, either input file can be an Excel workbook (`.xlsx` or `.xlsm`). This requires the `excel` extra (see Installation). The file type is detected from the extension, so a CSV ledger can be reconciled against an Excel statement.

- The first row of the sheet must contain the column headers. The same column names and validation rules as for CSV apply.
- By default the first sheet is read. Use `--sheet` to choose another one.
- Native Excel dates and numbers are read directly. Dates stored as text use `--date-format`, and text amounts use `--decimal-separator`.
- For cells with formulas, the value Excel last calculated and saved is used. If the file was generated by a program and never opened in Excel, such cells may be empty.
- Legacy `.xls` files are not supported. Save them as `.xlsx` in Excel first.
- `--delimiter` has no effect on Excel files.
- Error messages report the Excel row number (the header is row 1).
- The file size limit applies to the `.xlsx` file itself, which is compressed.

```bash
python -m reconkit run ledger.xlsx statement.csv --sheet "January" --out report
```

## 6. Running Your First Reconciliation

Place both input files in the same directory.

Run:

```bash
python -m reconkit run ledger.csv statement.csv --out report
```

ReconKit will process the files and save the reports in the `report` directory.

### Example output

```text
Uyğunlaşdı:        3
Ledger-də qalan:   1
Çıxarışda qalan:   1
Hesabatlar: report
```

This means:

- 3 transactions were matched.
- 1 ledger transaction remained unmatched.
- 1 bank statement transaction remained unmatched.

## 7. Command-Line Options

| Option | Default | Description |
|---|---|---|
| `ledger` | Required | Ledger file (`.csv`, `.xlsx`, `.xlsm`) |
| `statement` | Required | Bank statement file (`.csv`, `.xlsx`, `.xlsm`) |
| `--tolerance` | `0` | Maximum allowed amount difference |
| `--days` | `2` | Maximum date difference in days |
| `--invert-statement` | Disabled | Invert statement debit/credit directions |
| `--no-normalize-reference` | Disabled | Compare references strictly (case and whitespace matter) |
| `--ignore-separators` | Disabled | Ignore spaces, hyphens, underscores, dots and slashes in references |
| `--delimiter` | `,` | CSV delimiter (not used for Excel files) |
| `--decimal-separator` | `.` | Decimal separator |
| `--date-format` | `%Y-%m-%d` | Date format |
| `--currency` | None | Default currency when the file has no currency column |
| `--sheet` | First sheet | Sheet name for Excel files |
| `--out` | `.` | Output directory |

### Amount tolerance

By default, ReconKit requires exact amount equality for amount-based matching.

```bash
python -m reconkit run ledger.csv statement.csv --tolerance 0.05 --out report
```

This allows a maximum absolute difference of `0.05` in the transaction currency.

Tolerance is an absolute amount, not a percentage.

### Date window

By default, transactions can match when their dates differ by no more than two days.

```bash
python -m reconkit run ledger.csv statement.csv --days 5 --out report
```

### Combining tolerance and date window

```bash
python -m reconkit run ledger.csv statement.csv --tolerance 0.05 --days 3 --out report
```

### Custom CSV delimiter

```bash
python -m reconkit run ledger.csv statement.csv --delimiter ";" --out report
```

### Custom decimal separator

```bash
python -m reconkit run ledger.csv statement.csv --decimal-separator "," --out report
```

### Custom date format

```bash
python -m reconkit run ledger.csv statement.csv --date-format "%d/%m/%Y" --out report
```

### Default currency

```bash
python -m reconkit run ledger.csv statement.csv --currency AZN --out report
```

### Excel sheet

```bash
python -m reconkit run ledger.xlsx statement.csv --sheet "January" --out report
```

By default the first sheet of an Excel workbook is read. `--sheet` has no effect on CSV files. If both input files are Excel workbooks, the same sheet name is used for both.

### Invert statement directions

```bash
python -m reconkit run ledger.csv statement.csv --invert-statement --out report
```

### Reference normalization

By default, references are normalized before they are compared: leading and trailing whitespace is removed, letter case is ignored, and repeated spaces are collapsed. `inv-1` and `  INV-1 ` are therefore treated as the same reference.

To compare references strictly:

```bash
python -m reconkit run ledger.csv statement.csv --no-normalize-reference --out report
```

To also ignore spaces, hyphens, underscores, dots and slashes (`INV-001`, `INV 001` and `inv_001` become equal):

```bash
python -m reconkit run ledger.csv statement.csv --ignore-separators --out report
```

`--ignore-separators` is disabled by default because it can make different references look identical (for example `A-1B` and `A1-B`).

The two options cannot be combined. ReconKit exits with code `2` if both are given.

## 8. Matching Rules

ReconKit applies matching rules in the following order:

### 1. ExactReference

Matches transactions when all of the following are equal:

- Reference (after normalization, see below)
- Amount
- Currency
- Direction

A reference must be present and uniquely identify an eligible candidate.

By default, references are normalized before comparison (whitespace trimmed, letter case ignored, repeated spaces collapsed). A match that is equal only after normalization gets a confidence of `0.95` instead of `1.0`, and the match reason shows both original references. References that are blank after normalization never match.

In Python:

```python
ExactReference()                        # default: normalized comparison
ExactReference(normalize=False)         # strict comparison
ExactReference(ignore_separators=True)  # INV-001 == INV 001 == inv_001
```

### 2. AmountAndDate

Matches transactions when:

- Amounts are equal.
- Currencies are equal.
- Directions are equal.
- Date difference is within the configured date window.

When multiple candidates exist, the closest date is preferred. If multiple candidates have the same closest date difference, the rule does not select one.

### 3. AmountTolerance

This rule is enabled only when `--tolerance` is greater than zero.

It matches transactions when:

- Currency is equal.
- Direction is equal.
- Amount difference is within the configured tolerance.
- Date difference is within the configured date window.

The closest candidate is selected using amount difference first and date difference second. If multiple candidates have the same best values, no match is selected.

Once a transaction is matched, it is removed from the remaining candidate set and cannot be matched again.

### Deterministic matching

Within each rule, ReconKit evaluates all eligible pairs and selects the best-scoring pairs first. The result therefore does not depend on the row order of the ledger or the statement file.

If a pair is ambiguous (several different candidates are equally good), none of them is matched and they remain in the breaks report. Rows that are identical in every field except their `id` are treated as interchangeable: they are paired in `id` order, and any surplus rows are reported as breaks.

## 9. Understanding Match Results

Each match includes:

- Left transaction: Ledger record.
- Right transaction: Bank statement record.
- Rule: The rule that identified the match.
- Confidence: A calculated score between 0 and 1.
- Reason: A human-readable explanation of the match.

The confidence score is a rule-based indicator. It should not be interpreted as a statistically calibrated probability.

## 10. Generated Reports

ReconKit generates three report files:

```text
report/
├── result.json
├── matches.csv
└── breaks.csv
```

### result.json

Contains the reconciliation summary, matched transactions, unmatched transactions, matching rules, confidence scores, and explanations.

### matches.csv

Contains matched transaction IDs, currencies, amounts, differences, dates, matching rules, confidence scores, and explanations.

### breaks.csv

Contains unmatched transactions and their source: `ledger` or `statement`.

## 11. Using ReconKit in Python

```python
from reconkit.loaders import load_csv
from reconkit.reconciler import Reconciler
from reconkit.rules import (
    ExactReference,
    AmountAndDate,
    AmountTolerance,
)

ledger = load_csv("ledger.csv")
statement = load_csv("statement.csv")

rules = [
    ExactReference(),
    AmountAndDate(day_window=2),
    AmountTolerance(max_diff="0.05", day_window=2),
]

reconciler = Reconciler(rules)

result = reconciler.run(ledger, statement)

print(result.summary)

result.to_json("result.json")
result.matches_to_csv("matches.csv")
result.breaks_to_csv("breaks.csv")
```

## 12. CSV Loading Configuration

```python
from reconkit.loaders import load_csv

transactions = load_csv(
    "ledger.csv",
    date_format="%d/%m/%Y",
    delimiter=";",
    decimal_separator=",",
    thousands_separator=".",
    default_currency="AZN",
    id_prefix="LEDGER-",
    max_file_size=10 * 1024 * 1024,
    max_rows=5000,
)
```

You can also map custom CSV column names:

```python
transactions = load_csv(
    "ledger.csv",
    columns={
        "id": "Transaction ID",
        "date": "Transaction Date",
        "amount": "Transaction Amount",
        "currency": "Currency",
        "direction": "Type",
        "reference": "Reference Number",
        "description": "Details",
    },
)
```

By default:

- Maximum file size: 10 MB.
- Maximum data rows: 5,000.

Passing `None` disables an individual limit.

### Loading Excel files

```python
from reconkit.excel import load_excel

transactions = load_excel(
    "ledger.xlsx",
    sheet="January",
    default_currency="AZN",
)
```

`load_excel` accepts the same options as `load_csv` (`columns`, `date_format`, `decimal_separator`, `thousands_separator`, `default_currency`, `id_prefix`, `max_file_size`, `max_rows`) plus `sheet`. When `sheet` is omitted, the first sheet is read. It requires the `excel` extra and raises `ExcelFormatError`, a subclass of `CsvFormatError`.

## 13. Security and Data Validation

ReconKit includes:

- CSV and Excel file size limits.
- CSV and Excel row count limits.
- Header validation.
- Duplicate ID detection.
- Missing and extra cell detection.
- Invalid amount rejection.
- Non-finite decimal value rejection.
- Currency validation.
- CSV formula injection risk mitigation in generated text fields.

These measures help reduce common data-processing risks. They do not replace application-level security reviews or validation of financial results.

## 14. Current Limitations

- CSV and Excel (`.xlsx`, `.xlsm`) are the supported input formats. Legacy `.xls` is not supported.
- One-to-many matching is not supported.
- Many-to-one matching is not supported.
- Amount tolerance is absolute, not percentage-based.
- MT940 and CAMT.053 formats are not currently supported.
- Matching is based on configured rules and does not use machine learning.

## 15. Development

```bash
git clone https://github.com/elvinhaxverdiyev/recon_kit.git
cd recon_kit
uv sync
uv run pytest
uv run ruff check .
uv build
```

## 16. License

ReconKit is distributed under the MIT License.

See the [LICENSE](LICENSE) file for details.

## 17. Author

**Elvin Haxverdiyev**

- GitHub: [elvinhaxverdiyev](https://github.com/elvinhaxverdiyev)
- PyPI: [ledger-recon-kit](https://pypi.org/project/ledger-recon-kit/)

---

# Azərbaycan dilində sənədləşmə

## 1. ReconKit nədir?

Maliyyə əməliyyatlarının uyğunlaşdırılması mühasibat sistemində qeydə alınmış əməliyyatlarla bank çıxarışındakı əməliyyatların müqayisə edilməsi prosesidir.

Məsələn, şirkətin iki məlumat mənbəyi ola bilər:

- Daxili mühasibat sistemində qeydə alınmış ödənişlər.
- Bank tərəfindən təqdim edilmiş əməliyyat çıxarışı.

Hər iki mənbə eyni maliyyə fəaliyyətini əks etdirməli olsa da, əməliyyatların istinad nömrələri, tarixləri, təsvirləri və ya məbləğləri fərqlənə bilər.

Bu məlumatların əl ilə müqayisəsi vaxt aparır.

**ReconKit bu müqayisə prosesini avtomatlaşdırır.**

İki faylı (CSV və ya Excel) oxuyur, konfiqurasiya edilə bilən uyğunlaşdırma qaydalarını tətbiq edir, uyğun və uyğun olmayan əməliyyatları müəyyənləşdirir və strukturlaşdırılmış hesabatlar yaradır.

## 2. Hansı işləri görür?

ReconKit aşağıdakı imkanları təqdim edir:

- Ledger və bank çıxarışı əməliyyatlarının avtomatik müqayisəsi.
- Reference əsasında dəqiq uyğunlaşdırma (standart olaraq böyük/kiçik hərf və boşluq fərqi nəzərə alınmır).
- Məbləğ və tarix əsasında uyğunlaşdırma.
- Məbləğ tolerantlığının təyin edilməsi.
- Tarix fərqi pəncərəsinin təyin edilməsi.
- Debit və credit istiqamətlərinin idarə edilməsi.
- Bank çıxarışının istiqamətini çevirmək imkanı.
- Uyğunlaşdırma etibarlılıq göstəricisi və izahları.
- Determinist nəticə: nəticə giriş fayllarındakı sətirlərin sırasından asılı deyil.
- JSON və CSV hesabatlarının yaradılması.
- CSV və Excel (`.xlsx`, `.xlsm`) giriş dəstəyi, məlumatların yoxlanılması və giriş limitlərinin təyin edilməsi.

## 3. Necə işləyir?

Uyğunlaşdırma prosesi aşağıdakı mərhələlərdən ibarətdir:

1. Ledger faylı (CSV və ya Excel) yüklənir.
2. Bank çıxarışı faylı (CSV və ya Excel) yüklənir.
3. Fayl sətirləri yoxlanılır və Transaction obyektlərinə çevrilir.
4. Uyğunlaşdırma qaydaları prioritet sırası ilə tətbiq olunur.
5. Uyğun və uyğun olmayan əməliyyatlar ayrılır.
6. JSON və CSV hesabatları yaradılır.

## 4. Quraşdırılma

ReconKit PyPI platformasında yayımlanır.

### Tələblər

- Python 3.15 və ya daha yeni versiya.
- pip və ya uv paket meneceri.

Python versiyasını yoxlamaq:

```bash
python --version
```

### pip ilə quraşdırma

```bash
pip install ledger-recon-kit
```

Excel fayllarını (`.xlsx`, `.xlsm`) oxumaq üçün istəyə bağlı `excel` əlavəsini quraşdırın:

```bash
pip install "ledger-recon-kit[excel]"
```

### uv ilə quraşdırma

**Ayrıca CLI aləti kimi quraşdırma**

```bash
uv tool install ledger-recon-kit
```

**Mövcud virtual mühitə quraşdırma**

```bash
uv pip install ledger-recon-kit
```

**Excel dəstəyi ilə quraşdırma**

İstənilən əmrə istəyə bağlı `excel` əlavəsini əlavə edin:

```bash
uv tool install "ledger-recon-kit[excel]"
uv pip install "ledger-recon-kit[excel]"
```

### Quraşdırmanı yoxlamaq

ReconKit Python mühitinə quraşdırılıbsa:

```bash
python -c "import reconkit; print('ReconKit uğurla quraşdırıldı')"
```

CLI kömək bölməsini açmaq:

```bash
python -m reconkit --help
```

Əgər `uv tool install` ilə quraşdırılıbsa, ayrıca komandanı yoxlayın:

```bash
reconkit --help
```

**PyPI paketinin adı:** `ledger-recon-kit`

**Python import modulunun adı:** `reconkit`

## 5. CSV fayl formatı

ReconKit iki giriş faylı tələb edir (CSV və ya aşağıda izah olunan Excel):

- `ledger.csv`
- `statement.csv`

Hər iki faylda aşağıdakı məcburi sütunlar olmalıdır:

| Sütun | Məcburidir | İzah |
|---|---|---|
| `date` | Bəli | Əməliyyat tarixi |
| `amount` | Bəli | Əməliyyat məbləği |
| `id` | Xeyr | Əməliyyat identifikatoru |
| `currency` | Xeyr* | Valyuta |
| `direction` | Xeyr | Debit və ya credit |
| `reference` | Xeyr | Əməliyyat istinad nömrəsi |
| `description` | Xeyr | Əməliyyat təsviri |

*Valyuta sütunu yoxdursa, `--currency` vasitəsilə standart valyuta göstərilməlidir.*

### Ledger nümunəsi

```csv
id,date,amount,currency,direction,reference,description
L001,2026-11-01,150.00,AZN,credit,REF001,Customer payment
L002,2026-11-02,250.00,AZN,debit,REF002,Office expenses
L003,2026-11-03,300.00,AZN,credit,REF003,Service payment
L004,2026-11-04,450.00,AZN,debit,REF004,Equipment purchase
```

### Bank çıxarışı nümunəsi

```csv
id,date,amount,currency,direction,reference,description
B001,2026-11-01,150.00,AZN,credit,REF001,Incoming payment
B002,2026-11-02,250.00,AZN,debit,REF002,Office payment
B003,2026-11-04,300.00,AZN,credit,REF003,Service transaction
B004,2026-11-05,500.00,AZN,debit,REF005,Other transaction
```

### CSV yoxlama qaydaları

- Təkrarlanan sütun adları böyük-kiçik hərf fərqi nəzərə alınmadan yoxlanılır. Gözlənilən sahə adları isə konfiqurasiyaya uyğun olmalıdır.
- Məcburi sütunlar mövcud olmalıdır.
- Təkrarlanan əməliyyat ID-ləri qəbul edilmir.
- Əskik və artıq CSV xanaları qəbul edilmir.
- Tamamilə boş sətirlər ötürülür.
- Məbləğlər sonlu decimal ədədlər olmalıdır.
- Yükləndikdən sonra əməliyyat məbləğləri müsbət olmalıdır.
- Valyuta dəyəri boş ola bilməz.
- Dəstəklənən istiqamət dəyərləri: `debit`, `dr`, `d`, `credit`, `cr`, `c`.
- İstiqamət sütunu yoxdursa, mənfi məbləğlər debit, sıfır və müsbət məbləğlər credit kimi qəbul edilir. Sonra məbləğ mütləq qiymətə çevrilir.
- ID sütunu yoxdursa və ya ID boşdursa, avtomatik ID yaradılır.
- CSV faylları standart olaraq `utf-8-sig` kodlaşdırması ilə oxunur.

### Excel faylları (istəyə bağlı)

CSV əvəzinə hər iki giriş faylı Excel iş kitabı (`.xlsx` və ya `.xlsm`) ola bilər. Bunun üçün `excel` əlavəsi lazımdır (Quraşdırılma bölməsinə baxın). Fayl növü uzantıya görə təyin olunur, ona görə CSV ledger Excel çıxarışı ilə də uyğunlaşdırıla bilər.

- Vərəqin ilk sətri sütun başlıqlarından ibarət olmalıdır. CSV üçün olan sütun adları və yoxlama qaydaları burada da keçərlidir.
- Standart olaraq ilk vərəq oxunur. Başqa vərəq üçün `--sheet` istifadə edin.
- Excel-in doğma tarix və rəqəm xanaları birbaşa oxunur. Mətn kimi yazılmış tarixlər `--date-format`, mətn məbləğlər `--decimal-separator` ilə oxunur.
- Düsturlu xanalarda Excel-in son hesabladığı və saxladığı dəyər istifadə olunur. Fayl proqramla yaradılıb və Excel-də heç açılmayıbsa, belə xanalar boş ola bilər.
- Köhnə `.xls` formatı dəstəklənmir. Əvvəlcə Excel-də `.xlsx` kimi saxlayın.
- `--delimiter` Excel fayllarına təsir etmir.
- Xəta mesajlarında Excel-dəki sətir nömrəsi göstərilir (başlıq 1-ci sətirdir).
- Fayl ölçüsü limiti `.xlsx` faylının özünə, yəni sıxılmış ölçüsünə tətbiq olunur.

```bash
python -m reconkit run ledger.xlsx statement.csv --sheet "Yanvar" --out report
```

## 6. İlk uyğunlaşdırma əməliyyatı

Hər iki giriş faylını eyni qovluğa yerləşdirin.

Bu əmri icra edin:

```bash
python -m reconkit run ledger.csv statement.csv --out report
```

ReconKit faylları emal edəcək və hesabatları `report` qovluğunda saxlayacaq.

### Nümunə nəticə

```text
Uyğunlaşdı:        3
Ledger-də qalan:   1
Çıxarışda qalan:   1
Hesabatlar: report
```

Bu nəticə aşağıdakı mənanı verir:

- 3 əməliyyat uyğunlaşdırılıb.
- 1 ledger əməliyyatı uyğunlaşdırılmayıb.
- 1 bank çıxarışı əməliyyatı uyğunlaşdırılmayıb.

## 7. Komanda sətri parametrləri

| Parametr | Standart | İzah |
|---|---|---|
| `ledger` | Məcburidir | Ledger faylı (`.csv`, `.xlsx`, `.xlsm`) |
| `statement` | Məcburidir | Bank çıxarışı faylı (`.csv`, `.xlsx`, `.xlsm`) |
| `--tolerance` | `0` | İcazə verilən maksimum məbləğ fərqi |
| `--days` | `2` | Maksimum tarix fərqi, günlə |
| `--invert-statement` | Söndürülüb | Çıxarışın debit/credit istiqamətlərini çevirir |
| `--no-normalize-reference` | Söndürülüb | Reference-ləri sərt müqayisə edir (böyük/kiçik hərf və boşluq nəzərə alınır) |
| `--ignore-separators` | Söndürülüb | Reference-də boşluq, tire, alt xətt, nöqtə və slash-ı nəzərə almır |
| `--delimiter` | `,` | CSV ayırıcısı (Excel faylları üçün istifadə olunmur) |
| `--decimal-separator` | `.` | Onluq ayırıcı |
| `--date-format` | `%Y-%m-%d` | Tarix formatı |
| `--currency` | Yoxdur | Faylda valyuta sütunu olmadıqda standart valyuta |
| `--sheet` | İlk vərəq | Excel faylları üçün vərəq adı |
| `--out` | `.` | Hesabat qovluğu |

### Məbləğ tolerantlığı

Standart olaraq ReconKit məbləğ əsaslı uyğunlaşdırmada məbləğlərin tam eyni olmasını tələb edir.

Maksimum məbləğ fərqinə icazə vermək üçün:

```bash
python -m reconkit run ledger.csv statement.csv --tolerance 0.05 --out report
```

Bu, əməliyyat valyutasında maksimum `0.05` mütləq fərqə icazə verir.

Tolerantlıq faiz deyil, mütləq məbləğdir.

### Tarix pəncərəsi

Standart olaraq tarix fərqi maksimum iki gün ola bilər.

```bash
python -m reconkit run ledger.csv statement.csv --days 5 --out report
```

### Tolerantlıq və tarix pəncərəsini birlikdə istifadə etmək

```bash
python -m reconkit run ledger.csv statement.csv --tolerance 0.05 --days 3 --out report
```

### Xüsusi CSV ayırıcısı

```bash
python -m reconkit run ledger.csv statement.csv --delimiter ";" --out report
```

### Xüsusi onluq ayırıcı

```bash
python -m reconkit run ledger.csv statement.csv --decimal-separator "," --out report
```

### Xüsusi tarix formatı

```bash
python -m reconkit run ledger.csv statement.csv --date-format "%d/%m/%Y" --out report
```

### Standart valyuta

```bash
python -m reconkit run ledger.csv statement.csv --currency AZN --out report
```

### Excel vərəqi

```bash
python -m reconkit run ledger.xlsx statement.csv --sheet "Yanvar" --out report
```

Standart olaraq Excel iş kitabının ilk vərəqi oxunur. `--sheet` CSV fayllarına təsir etmir. Hər iki giriş faylı Excel-dirsə, eyni vərəq adı hər ikisi üçün istifadə olunur.

### Bank çıxarışının istiqamətini çevirmək

```bash
python -m reconkit run ledger.csv statement.csv --invert-statement --out report
```

### Reference normallaşdırması

Standart olaraq reference-lər müqayisədən əvvəl normallaşdırılır: kənar boşluqlar silinir, böyük/kiçik hərf fərqi nəzərə alınmır və ardıcıl boşluqlar birləşdirilir. Buna görə `inv-1` və `  INV-1 ` eyni reference sayılır.

Reference-ləri sərt müqayisə etmək üçün:

```bash
python -m reconkit run ledger.csv statement.csv --no-normalize-reference --out report
```

Boşluq, tire, alt xətt, nöqtə və slash-ı da nəzərə almamaq üçün (`INV-001`, `INV 001` və `inv_001` eyni olur):

```bash
python -m reconkit run ledger.csv statement.csv --ignore-separators --out report
```

`--ignore-separators` standart olaraq söndürülüb, çünki fərqli reference-ləri eyni göstərə bilər (məsələn, `A-1B` və `A1-B`).

Bu iki parametr birlikdə istifadə oluna bilməz. İkisi də verilərsə, ReconKit `2` çıxış kodu ilə dayanır.

## 8. Uyğunlaşdırma qaydaları

ReconKit uyğunlaşdırma qaydalarını aşağıdakı ardıcıllıqla tətbiq edir.

### 1. ExactReference

Aşağıdakı bütün göstəricilər eyni olduqda əməliyyatları uyğunlaşdırır:

- Reference (normallaşdırmadan sonra, aşağıya bax)
- Məbləğ
- Valyuta
- İstiqamət

Reference mövcud olmalı və uyğun namizədlər arasında unikal olmalıdır.

Standart olaraq reference-lər müqayisədən əvvəl normallaşdırılır (kənar boşluqlar silinir, böyük/kiçik hərf fərqi nəzərə alınmır, ardıcıl boşluqlar birləşdirilir). Yalnız normallaşdırmadan sonra eyni olan uyğunlaşmanın etibarlılığı `1.0` əvəzinə `0.95` olur və uyğunlaşma səbəbində hər iki orijinal reference göstərilir. Normallaşdırmadan sonra boş qalan reference heç vaxt uyğunlaşmır.

Python-da:

```python
ExactReference()                        # standart: normallaşdırılmış müqayisə
ExactReference(normalize=False)         # sərt müqayisə
ExactReference(ignore_separators=True)  # INV-001 == INV 001 == inv_001
```

### 2. AmountAndDate

Aşağıdakı şərtlər ödənildikdə əməliyyatları uyğunlaşdırır:

- Məbləğlər eynidir.
- Valyutalar eynidir.
- İstiqamətlər eynidir.
- Tarix fərqi təyin edilmiş tarix pəncərəsindədir.

Bir neçə namizəd olduqda tarix fərqi ən az olan seçilir. Eyni tarix fərqinə malik bir neçə namizəd varsa, qayda heç birini seçmir.

### 3. AmountTolerance

Bu qayda yalnız `--tolerance` sıfırdan böyük olduqda aktivləşir.

Aşağıdakı şərtlər ödənildikdə uyğunlaşdırma aparır:

- Valyuta eynidir.
- İstiqamət eynidir.
- Məbləğ fərqi təyin edilmiş tolerantlıq həddindədir.
- Tarix fərqi təyin edilmiş tarix pəncərəsindədir.

Əvvəlcə məbləğ fərqi, sonra tarix fərqi nəzərə alınaraq ən uyğun namizəd seçilir. Ən yaxşı göstəriciləri eyni olan bir neçə namizəd varsa, seçim edilmir.

Uyğunlaşdırılmış əməliyyat namizədlər siyahısından çıxarılır və yenidən uyğunlaşdırıla bilməz.

### Determinist uyğunlaşdırma

Hər qayda daxilində ReconKit bütün uyğun cütləri qiymətləndirir və ən yaxşı göstəricili cütləri əvvəlcə seçir. Buna görə nəticə ledger və ya çıxarış faylındakı sətirlərin sırasından asılı deyil.

Cüt qeyri-müəyyəndirsə (bir neçə fərqli namizəd eyni dərəcədə yaxşıdırsa), heç biri uyğunlaşdırılmır və hamısı break hesabatında qalır. `id` xaric bütün sahələri eyni olan sətirlər bir-birinin əvəzi sayılır: onlar `id` sırası ilə cütləşdirilir, artıq qalan sətirlər isə break kimi göstərilir.

## 9. Uyğunlaşdırma nəticələrini anlamaq

Hər uyğunlaşdırılmış əməliyyat aşağıdakı məlumatları ehtiva edir:

- Left transaction: Ledger qeydi.
- Right transaction: Bank çıxarışı qeydi.
- Rule: Uyğunlaşdırmanı həyata keçirən qayda.
- Confidence: 0 ilə 1 arasında hesablanan göstərici.
- Reason: Uyğunlaşdırmanın səbəbini izah edən mətn.

Confidence göstəricisi qayda əsaslı göstəricidir. Onu statistik olaraq kalibrasiya edilmiş ehtimal kimi qəbul etmək olmaz.

## 10. Yaradılan hesabatlar

ReconKit üç hesabat faylı yaradır:

```text
report/
├── result.json
├── matches.csv
└── breaks.csv
```

### result.json

Ümumi nəticələri, uyğunlaşdırılmış əməliyyatları, uyğunlaşdırılmamış əməliyyatları, uyğunlaşdırma qaydalarını, confidence göstəricilərini və izahları saxlayır.

### matches.csv

Uyğunlaşdırılmış əməliyyatların ID-lərini, valyutalarını, məbləğlərini, fərqlərini, tarixlərini, uyğunlaşdırma qaydalarını, confidence göstəricilərini və izahlarını saxlayır.

### breaks.csv

Uyğunlaşdırılmamış əməliyyatları və onların mənbəyini göstərir: `ledger` və ya `statement`.

## 11. Python layihəsində ReconKit-dən istifadə

```python
from reconkit.loaders import load_csv
from reconkit.reconciler import Reconciler
from reconkit.rules import (
    ExactReference,
    AmountAndDate,
    AmountTolerance,
)

ledger = load_csv("ledger.csv")
statement = load_csv("statement.csv")

rules = [
    ExactReference(),
    AmountAndDate(day_window=2),
    AmountTolerance(max_diff="0.05", day_window=2),
]

reconciler = Reconciler(rules)

result = reconciler.run(ledger, statement)

print(result.summary)

result.to_json("result.json")
result.matches_to_csv("matches.csv")
result.breaks_to_csv("breaks.csv")
```

## 12. CSV yükləmə konfiqurasiyası

```python
from reconkit.loaders import load_csv

transactions = load_csv(
    "ledger.csv",
    date_format="%d/%m/%Y",
    delimiter=";",
    decimal_separator=",",
    thousands_separator=".",
    default_currency="AZN",
    id_prefix="LEDGER-",
    max_file_size=10 * 1024 * 1024,
    max_rows=5000,
)
```

Xüsusi CSV sütun adlarını da xəritələndirmək mümkündür:

```python
transactions = load_csv(
    "ledger.csv",
    columns={
        "id": "Transaction ID",
        "date": "Transaction Date",
        "amount": "Transaction Amount",
        "currency": "Currency",
        "direction": "Type",
        "reference": "Reference Number",
        "description": "Details",
    },
)
```

Standart limitlər:

- Maksimum fayl ölçüsü: 10 MB.
- Maksimum məlumat sətirlərinin sayı: 5 000.

Ayrı-ayrı limitləri söndürmək üçün `None` ötürmək mümkündür.

### Excel fayllarını yükləmək

```python
from reconkit.excel import load_excel

transactions = load_excel(
    "ledger.xlsx",
    sheet="Yanvar",
    default_currency="AZN",
)
```

`load_excel` `load_csv` ilə eyni parametrləri (`columns`, `date_format`, `decimal_separator`, `thousands_separator`, `default_currency`, `id_prefix`, `max_file_size`, `max_rows`) və əlavə olaraq `sheet` qəbul edir. `sheet` verilməzsə, ilk vərəq oxunur. Bunun üçün `excel` əlavəsi lazımdır, xəta zamanı `CsvFormatError`-un alt sinfi olan `ExcelFormatError` yaranır.

## 13. Təhlükəsizlik və məlumat yoxlamaları

ReconKit aşağıdakı yoxlamaları həyata keçirir:

- CSV və Excel fayl ölçüsü limitləri.
- CSV və Excel sətir sayı limitləri.
- Başlıq yoxlaması.
- Təkrarlanan ID-lərin aşkarlanması.
- Əskik və artıq xanaların aşkarlanması.
- Yanlış məbləğlərin rədd edilməsi.
- Sonlu olmayan Decimal dəyərlərinin rədd edilməsi.
- Valyuta yoxlaması.
- Yaradılan mətn sahələrində CSV formula injection riskinin azaldılması.

Bu tədbirlər ümumi məlumat emalı risklərini azaltmağa kömək edir. Onlar tətbiq səviyyəsində təhlükəsizlik yoxlamalarını və maliyyə nəticələrinin təsdiqlənməsini əvəz etmir.

## 14. Mövcud məhdudiyyətlər

- CSV və Excel (`.xlsx`, `.xlsm`) giriş formatları dəstəklənir. Köhnə `.xls` dəstəklənmir.
- One-to-many uyğunlaşdırma dəstəklənmir.
- Many-to-one uyğunlaşdırma dəstəklənmir.
- Məbləğ tolerantlığı faizlə deyil, mütləq məbləğlə hesablanır.
- MT940 və CAMT.053 formatları hazırda dəstəklənmir.
- Uyğunlaşdırma konfiqurasiya edilmiş qaydalar əsasında aparılır və machine learning istifadə etmir.

## 15. İnkişaf mühiti

Repository-ni klonlayın:

```bash
git clone https://github.com/elvinhaxverdiyev/recon_kit.git
```

Layihə qovluğuna keçin:

```bash
cd recon_kit
```

İnkişaf asılılıqlarını quraşdırın:

```bash
uv sync
```

Testləri başladın:

```bash
uv run pytest
```

Kod keyfiyyətini yoxlayın:

```bash
uv run ruff check .
```

Paketi build edin:

```bash
uv build
```

## 16. Lisenziya

ReconKit MIT License əsasında yayımlanır.

Ətraflı məlumat üçün [LICENSE](LICENSE) faylına baxın.

## 17. Müəllif

**Elvin Haxverdiyev**

- GitHub: [elvinhaxverdiyev](https://github.com/elvinhaxverdiyev)
- PyPI: [ledger-recon-kit](https://pypi.org/project/ledger-recon-kit/)

---

**ReconKit — İzah edilə bilən maliyyə əməliyyatları uyğunlaşdırılması.**