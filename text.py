"""Every sentence and label the tool shows in Telugu and English, in one place.

One entry per sentence, Telugu and English side by side. Each sentence is a fixed
template; the {placeholders} are filled at run time with values the engine
computed. No language model writes, edits or fills any sentence when the app
runs: this module has no network or model access.

Rule for every entry: both languages use the same placeholders, in the same
order, and the same digits, so the numbers a reader sees are identical in both.
test_text.py checks this for every entry.

Telugu wording: see telugu_review.csv (made by review_sheet.py). Once a native
speaker on the team has reviewed it, Telugu wording changes come only from the
team.
"""

LANGS = ("te", "en")

SENTENCES = {
    # --- Each bill explained: split, reading check, total check, month under both billings, short run, power factor ---
    "bill.split": {
        "en": "Bill total ₹{total:,.2f}: fixed ₹{fixed:,.2f}, energy ₹{energy:,.2f} (on {units_billed_s} {billing_unit}), duty and levies ₹{levies:,.2f}, arrears and other non-current items ₹{noncurrent:,.2f}.",
        "te": "బిల్లు మొత్తం ₹{total:,.2f}: స్థిర ఛార్జీలు ₹{fixed:,.2f}, యూనిట్ ఛార్జీలు ₹{energy:,.2f} ({units_billed_s} {billing_unit} పై), డ్యూటీ మరియు ఇతర పన్నులు ₹{levies:,.2f}, బకాయిలు మరియు ఇతర పాత అంశాలు ₹{noncurrent:,.2f}.",
    },
    "bill.units_ok": {
        "en": "Meter readings: ({pres_s} − {prev_s}) × {mf_s} = {units_calc_s} {billing_unit}. This matches the {units_billed_s} {billing_unit} billed.",
        "te": "మీటర్ రీడింగ్: ({pres_s} − {prev_s}) × {mf_s} = {units_calc_s} {billing_unit}. ఇది బిల్లులోని {units_billed_s} {billing_unit} తో సరిపోతోంది.",
    },
    "bill.units_bad": {
        "en": "Meter readings: ({pres_s} − {prev_s}) × {mf_s} = {units_calc_s} {billing_unit}, but the bill shows {units_billed_s} {billing_unit}. Check the reading.",
        "te": "మీటర్ రీడింగ్: ({pres_s} − {prev_s}) × {mf_s} = {units_calc_s} {billing_unit}, కానీ బిల్లులో {units_billed_s} {billing_unit} ఉన్నాయి. రీడింగ్ ఒకసారి సరిచూసుకోండి.",
    },
    "bill.qty_bad": {
        "en": "The bill charges energy on {units_billed_s} {billing_unit}, but the separate {billing_unit} entry is {qty_field_s} {billing_unit}. These should be the same. Check which figure is on the bill.",
        "te": "బిల్లులో యూనిట్ ఛార్జీ {units_billed_s} {billing_unit} పై వేశారు, కానీ విడిగా నమోదు చేసిన {billing_unit} విలువ {qty_field_s} {billing_unit}. ఈ రెండూ ఒకటే కావాలి. బిల్లులో ఏ సంఖ్య ఉందో సరిచూసుకోండి.",
    },
    "bill.total_ok": {
        "en": "The printed charges add up to ₹{total_sum:,.2f}. This matches the printed total of ₹{total:,.2f}.",
        "te": "బిల్లులోని ఛార్జీల మొత్తం ₹{total_sum:,.2f}. ఇది ముద్రించిన బిల్లు మొత్తం ₹{total:,.2f} తో సరిపోతోంది.",
    },
    "bill.total_bad": {
        "en": "The printed charges add up to ₹{total_sum:,.2f}, but the printed total is ₹{total:,.2f}. Unexplained amount: ₹{total_gap:,.2f}.",
        "te": "బిల్లులోని ఛార్జీల మొత్తం ₹{total_sum:,.2f}, కానీ ముద్రించిన బిల్లు మొత్తం ₹{total:,.2f}. వివరణ లేని తేడా: ₹{total_gap:,.2f}.",
    },
    "bill.off_lower": {
        "en": "Under off-season billing, this month's fixed and energy charges ({units_billed_s} {billing_unit}) would be ₹{absdiff:,.2f} lower by our reading of the tariff. Confirm with the DISCOM before acting.",
        "te": "ఆఫ్-సీజన్ బిల్లింగ్‌లో ఈ నెల స్థిర మరియు యూనిట్ ఛార్జీలు ({units_billed_s} {billing_unit}) మా టారిఫ్ అవగాహన ప్రకారం ₹{absdiff:,.2f} తక్కువగా ఉండేవి. నిర్ణయానికి ముందు డిస్కమ్‌తో నిర్ధారించుకోండి.",
    },
    "bill.off_higher": {
        "en": "Under off-season billing, this month's fixed and energy charges ({units_billed_s} {billing_unit}) would be ₹{absdiff:,.2f} higher by our reading of the tariff.",
        "te": "ఆఫ్-సీజన్ బిల్లింగ్‌లో ఈ నెల స్థిర మరియు యూనిట్ ఛార్జీలు ({units_billed_s} {billing_unit}) మా టారిఫ్ అవగాహన ప్రకారం ₹{absdiff:,.2f} ఎక్కువగా ఉండేవి.",
    },
    "bill.off_same": {
        "en": "Under off-season billing, this month's fixed and energy charges ({units_billed_s} {billing_unit}) would be the same by our reading of the tariff (difference ₹{absdiff:,.2f}).",
        "te": "ఆఫ్-సీజన్ బిల్లింగ్‌లో కూడా ఈ నెల స్థిర మరియు యూనిట్ ఛార్జీలు ({units_billed_s} {billing_unit}) మా టారిఫ్ అవగాహన ప్రకారం అంతే ఉండేవి (తేడా ₹{absdiff:,.2f}).",
    },
    "bill.short_run": {
        "en": "Short run (our own indicator, not a tariff term): recorded demand was {recorded_s}, above the {pct_s}% level of {limit30_s}, while units were only {lf_s}% of what that demand would give running all hours. Our threshold is {thr_s}%.",
        "te": "కొద్దిసేపు రన్ (ఇది మా సొంత సూచిక, టారిఫ్‌లోని పదం కాదు): రికార్డ్ అయిన డిమాండ్ {recorded_s}; ఇది {pct_s}% స్థాయి {limit30_s} కంటే ఎక్కువ. కానీ వాడకం, ఆ డిమాండ్‌తో అన్ని గంటలూ నడిస్తే వచ్చే యూనిట్లలో {lf_s}% మాత్రమే. మా పరిమితి {thr_s}%.",
    },
    "bill.pf": {
        "en": "Average power factor this month: {pf}.",
        "te": "ఈ నెల సగటు పవర్ ఫ్యాక్టర్: {pf}.",
    },
    "bill.na": {
        "en": "{what}: not available. Not entered: {fields}.",
        "te": "{what}: అందుబాటులో లేదు. నమోదు చేయనివి: {fields}.",
    },
    "bill.na_zero": {
        "en": "{what}: not available, because {fields} is zero.",
        "te": "{what}: అందుబాటులో లేదు, ఎందుకంటే {fields} సున్నా.",
    },
    # --- Seasonal declaration: yearly totals for the season the owner chose, marks, limits ---
    "season.season": {
        "en": "{a} to {b}, {length} months",
        "te": "{a} నుండి {b} వరకు, {length} నెలలు",
    },
    "season.partial": {
        "en": "PARTIAL YEAR: bills for only {n} months are loaded (out of 12). Missing: {missing}. The yearly totals below cover only the loaded months.",
        "te": "పాక్షిక సంవత్సరం: {n} నెలల బిల్లులు మాత్రమే ఉన్నాయి (12 నెలలకు గాను). లేని నెలలు: {missing}. కింది వార్షిక మొత్తాలు ఉన్న నెలలకు మాత్రమే వర్తిస్తాయి.",
    },
    "season.already": {
        "en": "The bills for {months} are marked as declared off-season, so the mill already appears to be on seasonal billing. The comparison is therefore shown the other way round: seasonal billing first, then no declaration.",
        "te": "{months} బిల్లుల్లో ఆఫ్-సీజన్ డిక్లరేషన్ గుర్తు ఉంది, కాబట్టి మిల్లు ఇప్పటికే సీజనల్ బిల్లింగ్‌లో ఉన్నట్టు కనిపిస్తోంది. అందువల్ల పోలికను తిరగేసి చూపిస్తున్నాం: ముందు సీజనల్ బిల్లింగ్, తర్వాత డిక్లరేషన్ లేకుండా.",
    },
    "season.totals_fwd": {
        "en": "With no declaration, fixed and energy charges for the {n} loaded months come to ₹{none:,.2f}. With the season {season} declared and the other months billed as off-season, they come to ₹{decl:,.2f}.",
        "te": "డిక్లరేషన్ లేకుండా, ఉన్న {n} నెలల స్థిర మరియు యూనిట్ ఛార్జీలు ₹{none:,.2f}. {season} సీజన్‌గా డిక్లేర్ చేసి, మిగతా నెలలు ఆఫ్-సీజన్‌గా బిల్ అయితే, అవి ₹{decl:,.2f}.",
    },
    "season.totals_rev": {
        "en": "With the season {season} declared and the other months billed as off-season, fixed and energy charges for the {n} loaded months come to ₹{decl:,.2f}. With no declaration, they would come to ₹{none:,.2f}.",
        "te": "{season} సీజన్‌గా డిక్లేర్ చేసి, మిగతా నెలలు ఆఫ్-సీజన్‌గా బిల్ అయితే, ఉన్న {n} నెలల స్థిర మరియు యూనిట్ ఛార్జీలు ₹{decl:,.2f}. డిక్లరేషన్ లేకుండా అయితే అవి ₹{none:,.2f}.",
    },
    "season.diff_lower": {
        "en": "That is ₹{absdiff:,.2f} lower by our reading of the tariff.",
        "te": "ఇది మా టారిఫ్ అవగాహన ప్రకారం ₹{absdiff:,.2f} తక్కువ.",
    },
    "season.diff_higher": {
        "en": "That is ₹{absdiff:,.2f} higher by our reading of the tariff.",
        "te": "ఇది మా టారిఫ్ అవగాహన ప్రకారం ₹{absdiff:,.2f} ఎక్కువ.",
    },
    "season.diff_same": {
        "en": "The two totals are the same by our reading of the tariff (difference ₹{absdiff:,.2f}).",
        "te": "మా టారిఫ్ అవగాహన ప్రకారం రెండు మొత్తాలు సమానం (తేడా ₹{absdiff:,.2f}).",
    },
    "season.higher": {
        "en": "{month}: billed as off-season, this month comes to ₹{off:,.2f}, against ₹{normal:,.2f} under normal billing. That is ₹{higher_by:,.2f} HIGHER.",
        "te": "{month}: ఆఫ్-సీజన్‌గా బిల్ అయితే ఈ నెల ₹{off:,.2f} అవుతుంది; సాధారణ బిల్లింగ్‌లో ₹{normal:,.2f}. అంటే ₹{higher_by:,.2f} ఎక్కువ.",
    },
    "season.r_demand": {
        "en": "Recorded demand ({recorded_s}) is above {pct_s}% of contracted ({limit_s}), so the off-season fixed charge is set by recorded demand.",
        "te": "రికార్డ్ అయిన డిమాండ్ ({recorded_s}) కాంట్రాక్ట్ లోడ్‌లో {pct_s}% ({limit_s}) కంటే ఎక్కువ, కాబట్టి ఆఫ్-సీజన్ స్థిర ఛార్జీ రికార్డ్ అయిన డిమాండ్‌పైనే పడుతుంది.",
    },
    "season.r_units": {
        "en": "Units billed ({units_s} {billing_unit}) are above this month's break-even of {be_s} {billing_unit}.",
        "te": "బిల్ అయిన యూనిట్లు ({units_s} {billing_unit}) ఈ నెల బ్రేక్-ఈవెన్ {be_s} {billing_unit} కంటే ఎక్కువ.",
    },
    "season.short_extra": {
        "en": "{month}: short-run month (our own indicator). Billed as off-season, its fixed charge is on recorded demand ({recorded_s}) and comes to ₹{on_recorded:,.2f}. On the {pct_s}% floor ({limit_s}) it would be ₹{on_floor:,.2f}. The run adds ₹{extra_fixed:,.2f}.",
        "te": "{month}: కొద్దిసేపు రన్ అయిన నెల (మా సొంత సూచిక). ఆఫ్-సీజన్‌గా బిల్ అయితే స్థిర ఛార్జీ రికార్డ్ అయిన డిమాండ్ ({recorded_s}) పై పడి ₹{on_recorded:,.2f} అవుతుంది. {pct_s}% కనీస స్థాయి ({limit_s}) పై అయితే ₹{on_floor:,.2f}. ఆ రన్ వల్ల ₹{extra_fixed:,.2f} అదనం.",
    },
    "season.short_total": {
        "en": "{k} off-season months in this plan are short-run months: {months}. The extra fixed charges caused by those runs add up to ₹{total:,.2f}.",
        "te": "ఈ ప్లాన్‌లో {k} ఆఫ్-సీజన్ నెలలు కొద్దిసేపు రన్ అయిన నెలలు: {months}. ఆ రన్‌ల వల్ల పడిన అదనపు స్థిర ఛార్జీల మొత్తం ₹{total:,.2f}.",
    },
    "season.conflict": {
        "en": "The chosen season includes {months}, which the bills mark as declared off-season. Check the chosen season against the bills.",
        "te": "ఎంచుకున్న సీజన్‌లో {months} ఉన్నాయి, కానీ బిల్లుల్లో వాటికి ఆఫ్-సీజన్ డిక్లరేషన్ గుర్తు ఉంది. ఎంచుకున్న సీజన్‌ను బిల్లులతో సరిచూసుకోండి.",
    },
    "season.limit.1": {
        "en": "Past bills show how the mill ran under its current billing.",
        "te": "పాత బిల్లులు మిల్లు ప్రస్తుత బిల్లింగ్‌లో ఎలా నడిచిందో మాత్రమే చూపిస్తాయి.",
    },
    "season.limit.2": {
        "en": "A change of season needs one month's notice and is allowed twice a year, by our reading of the order.",
        "te": "మా టారిఫ్ అవగాహన ప్రకారం, సీజన్ మార్పుకు ఒక నెల ముందు నోటీసు ఇవ్వాలి; ఏడాదికి రెండుసార్లు మాత్రమే మార్చుకోవచ్చు.",
    },
    "season.limit.3": {
        "en": "Time-of-day rates and any minimum energy charge in the off-season are not modelled.",
        "te": "టైమ్-ఆఫ్-డే రేట్లు, ఆఫ్-సీజన్‌లో కనీస యూనిట్ ఛార్జీ ఈ లెక్కలో చేర్చలేదు.",
    },
    "season.limit.4": {
        "en": "This is the arithmetic for the season you chose. It is not a recommendation. Any change must be confirmed with the DISCOM.",
        "te": "ఇది మీరు ఎంచుకున్న సీజన్‌కు లెక్క మాత్రమే. ఇది సిఫార్సు కాదు. ఏ మార్పునైనా డిస్కమ్‌తో నిర్ధారించుకోవాలి.",
    },
    # --- Standby months and run months ---
    "group.none": {
        "en": "{label}: none among the loaded bills.",
        "te": "{label}: ఉన్న బిల్లుల్లో ఏవీ లేవు.",
    },
    "group.fixed": {
        "en": "{label}: {n} ({months}). Fixed charges printed on these bills add up to ₹{fixed:,.2f}.",
        "te": "{label}: {n} ({months}). ఈ బిల్లుల్లో ముద్రించిన స్థిర ఛార్జీల మొత్తం ₹{fixed:,.2f}.",
    },
    "group.fixed_na": {
        "en": "{label}: {n} ({months}). Total of printed fixed charges: not available. Fixed charge not entered for: {missing}.",
        "te": "{label}: {n} ({months}). ముద్రించిన స్థిర ఛార్జీల మొత్తం: అందుబాటులో లేదు. స్థిర ఛార్జీ నమోదు చేయని నెలలు: {missing}.",
    },
    # --- Printed charges beside our reading of the tariff ---
    "recompute.outside": {
        "en": "{month} is outside the tariff year in our config ({fy}); rates assumed unchanged, not verified.",
        "te": "{month} మా కాన్ఫిగ్‌లోని టారిఫ్ సంవత్సరం ({fy}) బయట ఉంది; రేట్లు మారలేదని అనుకున్నాం, ఇది నిర్ధారించలేదు.",
    },
    "recompute.fixed": {
        "en": "Fixed charge by our reading, {mode} rules: billing demand {bd_s} × ₹{demand_rate:,.2f} = ₹{fixed_calc:,.2f}.",
        "te": "మా టారిఫ్ అవగాహన ప్రకారం స్థిర ఛార్జీ ({mode} నిబంధనలు): బిల్లింగ్ డిమాండ్ {bd_s} × ₹{demand_rate:,.2f} = ₹{fixed_calc:,.2f}.",
    },
    "recompute.fixed_excess": {
        "en": "Fixed charge by our reading, {mode} rules: billing demand {bd_s} × ₹{demand_rate:,.2f} + demand above contracted {ex_s} × ₹{excess_rate:,.2f} = ₹{fixed_calc:,.2f}.",
        "te": "మా టారిఫ్ అవగాహన ప్రకారం స్థిర ఛార్జీ ({mode} నిబంధనలు): బిల్లింగ్ డిమాండ్ {bd_s} × ₹{demand_rate:,.2f} + కాంట్రాక్ట్ కంటే ఎక్కువ డిమాండ్ {ex_s} × ₹{excess_rate:,.2f} = ₹{fixed_calc:,.2f}.",
    },
    "recompute.energy": {
        "en": "Energy charge by our reading, {mode} rules: {eu_s} {billing_unit} × ₹{energy_rate:,.2f} = ₹{energy_calc:,.2f}.",
        "te": "మా టారిఫ్ అవగాహన ప్రకారం యూనిట్ ఛార్జీ ({mode} నిబంధనలు): {eu_s} {billing_unit} × ₹{energy_rate:,.2f} = ₹{energy_calc:,.2f}.",
    },
    "recompute.energy_min": {
        "en": "Energy charge by our reading, {mode} rules: minimum {eu_s} {billing_unit} (billed: {units_s} {billing_unit}) × ₹{energy_rate:,.2f} = ₹{energy_calc:,.2f}.",
        "te": "మా టారిఫ్ అవగాహన ప్రకారం యూనిట్ ఛార్జీ ({mode} నిబంధనలు): కనీస యూనిట్లు {eu_s} {billing_unit} (బిల్ అయినవి: {units_s} {billing_unit}) × ₹{energy_rate:,.2f} = ₹{energy_calc:,.2f}.",
    },
    "recompute.match": {
        "en": "Printed on the bill: ₹{printed:,.2f}. This matches.",
        "te": "బిల్లులో ముద్రించినది: ₹{printed:,.2f}. ఇది సరిపోతోంది.",
    },
    "recompute.mismatch": {
        "en": "Printed on the bill: ₹{printed:,.2f}. This does not match our reading of the tariff. Difference: ₹{diff:,.2f}.",
        "te": "బిల్లులో ముద్రించినది: ₹{printed:,.2f}. ఇది మా టారిఫ్ అవగాహనతో సరిపోలడం లేదు. తేడా: ₹{diff:,.2f}.",
    },
    "recompute.na": {
        "en": "Comparison with the printed charge: not available. Not entered: {fields}.",
        "te": "ముద్రించిన ఛార్జీతో పోలిక: అందుబాటులో లేదు. నమోదు చేయనివి: {fields}.",
    },
    "recompute.tod_note": {
        "en": "Time-of-day units are entered for this bill ({parts}), so time-of-day billing applies. It is not modelled here, so a difference in the energy charge is expected.",
        "te": "ఈ బిల్లుకు టైమ్-ఆఫ్-డే యూనిట్లు నమోదు చేశారు ({parts}), కాబట్టి టైమ్-ఆఫ్-డే బిల్లింగ్ వర్తిస్తుంది. అది ఈ లెక్కలో లేదు, అందువల్ల యూనిట్ ఛార్జీలో తేడా రావడం సహజం.",
    },
    "recompute.tod_ok": {
        "en": "Time-of-day units: {p_s} + {o_s} + {n_s} = {sum_s} {billing_unit}. This matches the {billed_s} {billing_unit} billed.",
        "te": "టైమ్-ఆఫ్-డే యూనిట్లు: {p_s} + {o_s} + {n_s} = {sum_s} {billing_unit}. ఇది బిల్ అయిన {billed_s} {billing_unit} తో సరిపోతోంది.",
    },
    "recompute.tod_bad": {
        "en": "Time-of-day units: {p_s} + {o_s} + {n_s} = {sum_s} {billing_unit}, but the bill shows {billed_s} {billing_unit} billed.",
        "te": "టైమ్-ఆఫ్-డే యూనిట్లు: {p_s} + {o_s} + {n_s} = {sum_s} {billing_unit}, కానీ బిల్లులో బిల్ అయినవి {billed_s} {billing_unit}.",
    },
    "recompute.tod_na": {
        "en": "Time-of-day units check: not available. Not entered: {fields}.",
        "te": "టైమ్-ఆఫ్-డే యూనిట్ల తనిఖీ: అందుబాటులో లేదు. నమోదు చేయనివి: {fields}.",
    },
    "recompute.left_out": {
        "en": "Our reading leaves out the following, and any of them could explain the difference: time-of-day rates; customer charge; the LT rate above {max_s} kW; excess-energy multipliers; any minimum energy in the off-season; and tariff values still marked unverified ({unverified}/{tariff_values}).",
        "te": "మా లెక్కలో ఇవి చేర్చలేదు; వీటిలో ఏదైనా ఈ తేడాకు కారణం కావచ్చు: టైమ్-ఆఫ్-డే రేట్లు; కస్టమర్ ఛార్జీ; {max_s} kW పైన LT రేటు; అదనపు యూనిట్లపై మల్టిప్లయర్లు; ఆఫ్-సీజన్‌లో కనీస యూనిట్ ఛార్జీ; ఇంకా నిర్ధారించని టారిఫ్ విలువలు ({unverified}/{tariff_values}).",
    },
    # --- Electricity cost per quintal of paddy milled ---
    "tonnage.fixed": {
        "en": "{month}: fixed electricity cost per quintal ₹{value:,.2f} (printed fixed charge ₹{amount:,.2f} ÷ {q_s} quintals of paddy milled).",
        "te": "{month}: క్వింటాల్‌కు స్థిర విద్యుత్ ఖర్చు ₹{value:,.2f} (ముద్రించిన స్థిర ఛార్జీ ₹{amount:,.2f} ÷ మిల్లింగ్ చేసిన ధాన్యం {q_s} క్వింటాళ్లు).",
    },
    "tonnage.variable": {
        "en": "{month}: variable electricity cost per quintal ₹{value:,.2f} (printed energy charge, duty and other levies ₹{amount:,.2f} ÷ {q_s} quintals of paddy milled).",
        "te": "{month}: క్వింటాల్‌కు మారే విద్యుత్ ఖర్చు ₹{value:,.2f} (ముద్రించిన యూనిట్ ఛార్జీ, డ్యూటీ, ఇతర పన్నులు ₹{amount:,.2f} ÷ మిల్లింగ్ చేసిన ధాన్యం {q_s} క్వింటాళ్లు).",
    },
    "tonnage.na": {
        "en": "{month}: {what}: not available. Not entered: {fields}.",
        "te": "{month}: {what}: అందుబాటులో లేదు. నమోదు చేయనివి: {fields}.",
    },
    "tonnage.zero": {
        "en": "{month}: cost per quintal: not available, because paddy milled is entered as zero in a run month.",
        "te": "{month}: క్వింటాల్‌కు ఖర్చు: అందుబాటులో లేదు, ఎందుకంటే రన్ నెలలో మిల్లింగ్ చేసిన ధాన్యం సున్నాగా నమోదైంది.",
    },
    "tonnage.standby": {
        "en": "{month}: standby month with no paddy milled. Standby cost: fixed ₹{fixed:,.2f}, variable ₹{variable:,.2f}. No per-quintal figure is worked out.",
        "te": "{month}: ధాన్యం మిల్లింగ్ లేని స్టాండ్‌బై నెల. స్టాండ్‌బై ఖర్చు: స్థిర ₹{fixed:,.2f}, మారే ఖర్చు ₹{variable:,.2f}. క్వింటాల్‌కు లెక్క వేయలేదు.",
    },
    "tonnage.standby_na": {
        "en": "{month}: standby month with no paddy milled. Standby cost: not available. Not entered: {fields}.",
        "te": "{month}: ధాన్యం మిల్లింగ్ లేని స్టాండ్‌బై నెల. స్టాండ్‌బై ఖర్చు: అందుబాటులో లేదు. నమోదు చేయనివి: {fields}.",
    },
    "tonnage.charge": {
        "en": "{month}: electricity per quintal ₹{total:,.2f} (fixed plus variable), beside the milling charge you entered of ₹{charge:,.2f} per quintal. That is {pct_s}% of it.",
        "te": "{month}: క్వింటాల్‌కు విద్యుత్ ఖర్చు ₹{total:,.2f} (స్థిర + మారే ఖర్చు); మీరు నమోదు చేసిన మిల్లింగ్ ఛార్జీ క్వింటాల్‌కు ₹{charge:,.2f}. అందులో ఇది {pct_s}%.",
    },
    "tonnage.privacy": {
        "en": "Paddy milled stays in this browser session only. It is not written to disk, and it is left out of the printable summary unless you tick the box to include it.",
        "te": "మిల్లింగ్ చేసిన ధాన్యం వివరాలు ఈ బ్రౌజర్ సెషన్‌లో మాత్రమే ఉంటాయి. వాటిని డిస్క్‌లో రాయము; మీరు బాక్స్ టిక్ చేస్తేనే అవి ప్రింట్ సారాంశంలో చేరుతాయి.",
    },
    "tonnage.units": {
        "en": "{month}: units billed per quintal {value:,.2f} {unit} ({amount_s} {unit} ÷ {q_s} quintals of paddy milled).",
        "te": "{month}: క్వింటాల్‌కు బిల్ అయిన యూనిట్లు {value:,.2f} {unit} ({amount_s} {unit} ÷ మిల్లింగ్ చేసిన ధాన్యం {q_s} క్వింటాళ్లు).",
    },
    "tonnage.flag_wait": {
        "en": "Units billed per quintal ({unit}): unusual months are not flagged. Bill periods with this figure: {n}. At least {need} are needed.",
        "te": "క్వింటాల్‌కు బిల్ అయిన యూనిట్లు ({unit}): అసాధారణ నెలలను గుర్తించడం లేదు. ఈ లెక్క ఉన్న బిల్ కాలాలు: {n}. కనీసం {need} కావాలి.",
    },
    "tonnage.flag_above": {
        "en": "{month}: units billed per quintal ({value:,.2f} {unit}) are above the highest of this mill's other {others} months by more than {m_s}% (other months: {lo:,.2f} to {hi:,.2f} {unit}). This is our own indicator and compares only with this mill's own months.",
        "te": "{month}: క్వింటాల్‌కు బిల్ అయిన యూనిట్లు ({value:,.2f} {unit}) ఈ మిల్లు మిగతా {others} నెలల గరిష్ఠం కంటే {m_s}% కంటే ఎక్కువ (మిగతా నెలలు: {lo:,.2f} నుండి {hi:,.2f} {unit}). ఇది మా సొంత సూచిక; ఈ మిల్లు సొంత నెలలతో మాత్రమే పోలుస్తుంది.",
    },
    "tonnage.flag_below": {
        "en": "{month}: units billed per quintal ({value:,.2f} {unit}) are below the lowest of this mill's other {others} months by more than {m_s}% (other months: {lo:,.2f} to {hi:,.2f} {unit}). This is our own indicator and compares only with this mill's own months.",
        "te": "{month}: క్వింటాల్‌కు బిల్ అయిన యూనిట్లు ({value:,.2f} {unit}) ఈ మిల్లు మిగతా {others} నెలల కనిష్ఠం కంటే {m_s}% కంటే తక్కువ (మిగతా నెలలు: {lo:,.2f} నుండి {hi:,.2f} {unit}). ఇది మా సొంత సూచిక; ఈ మిల్లు సొంత నెలలతో మాత్రమే పోలుస్తుంది.",
    },
    "tonnage.flag_none": {
        "en": "Units billed per quintal ({unit}): no month is outside this mill's own range by more than {m_s}% ({n} bill periods compared).",
        "te": "క్వింటాల్‌కు బిల్ అయిన యూనిట్లు ({unit}): ఏ నెలా ఈ మిల్లు సొంత పరిధికి {m_s}% కంటే ఎక్కువ దూరంలో లేదు ({n} బిల్ కాలాలు పోల్చాం).",
    },
    # --- What this tool cannot conclude (panel on every results page and on the summary) ---
    "cannot.title": {
        "en": "What this tool cannot conclude",
        "te": "ఈ టూల్ తేల్చి చెప్పలేని విషయాలు",
    },
    "cannot.item.1": {
        "en": "Whether the DISCOM made a billing error. A difference only means the bill does not match our reading of the tariff.",
        "te": "డిస్కమ్ బిల్లింగ్‌లో పొరపాటు చేసిందా లేదా అనేది. తేడా కనిపిస్తే, బిల్లు మా టారిఫ్ అవగాహనతో సరిపోలడం లేదని మాత్రమే అర్థం.",
    },
    "cannot.item.2": {
        "en": "Whether a change in billing, such as declaring a season, will lower your future bills. The tool shows arithmetic on past bills and promises no savings.",
        "te": "సీజన్ డిక్లేర్ చేయడం వంటి బిల్లింగ్ మార్పు వల్ల మీ రాబోయే బిల్లులు తగ్గుతాయా అనేది. ఈ టూల్ పాత బిల్లులపై లెక్క మాత్రమే చూపిస్తుంది; ఎలాంటి ఆదా హామీ ఇవ్వదు.",
    },
    "cannot.item.3": {
        "en": "Anything about your wiring, motors, capacitors or electrical safety. The tool gives no electrical advice; power factor is shown only as a figure from the bill.",
        "te": "మీ వైరింగ్, మోటార్లు, కెపాసిటర్లు లేదా విద్యుత్ భద్రత గురించి ఏదీ. ఈ టూల్ విద్యుత్ సలహా ఇవ్వదు; పవర్ ఫ్యాక్టర్‌ను బిల్లులోని సంఖ్యగా మాత్రమే చూపిస్తుంది.",
    },
    "cannot.item.4": {
        "en": "The effect of charges it does not model: time-of-day rates, customer charge, excess-energy multipliers, any minimum energy in the off-season, and LT connections above {max_s} kW.",
        "te": "ఈ లెక్కలో చేర్చని ఛార్జీల ప్రభావం: టైమ్-ఆఫ్-డే రేట్లు, కస్టమర్ ఛార్జీ, అదనపు యూనిట్లపై మల్టిప్లయర్లు, ఆఫ్-సీజన్‌లో కనీస యూనిట్ ఛార్జీ, {max_s} kW పైన ఉన్న LT కనెక్షన్లు.",
    },
    "cannot.item.5": {
        "en": "Whether electricity duty, FPPCA, true-up and other levies are right. These are read from the bill and never computed or checked.",
        "te": "విద్యుత్ డ్యూటీ, FPPCA, ట్రూ-అప్, ఇతర పన్నులు సరిగ్గా ఉన్నాయా అనేది. వీటిని బిల్లు నుండి తీసుకుంటాం; లెక్కించము, తనిఖీ చేయము.",
    },
    "cannot.item.6": {
        "en": "Whether its tariff values are right. They come from our team's reading of the order for {fy}; {unverified} of the {total} values are not yet verified against the order.",
        "te": "దీని టారిఫ్ విలువలు సరైనవా అనేది. అవి {fy} ఆర్డర్‌పై మా బృందం అవగాహన నుండి వచ్చాయి; {unverified} విలువలు (మొత్తం {total} లో) ఇంకా ఆర్డర్‌తో సరిచూడలేదు.",
    },
    "cannot.item.7": {
        "en": "Whether the figures you entered are the figures printed on the bill. It works only with what you checked and confirmed.",
        "te": "మీరు నమోదు చేసిన సంఖ్యలు బిల్లులో ముద్రించినవేనా అనేది. మీరు సరిచూసి నిర్ధారించిన వాటితోనే ఇది పనిచేస్తుంది.",
    },
    "cannot.item.8": {
        "en": "Anything that needs a figure you did not enter. Such checks say \"not available\"; nothing is estimated.",
        "te": "మీరు నమోదు చేయని సంఖ్య అవసరమైన ఏ విషయమూ. అలాంటి తనిఖీలు \"అందుబాటులో లేదు\" అని చూపిస్తాయి; ఏదీ అంచనా వేయము.",
    },
    "cannot.item.9": {
        "en": "Whether your connection qualifies for seasonal billing, or is in the right tariff category. The tool takes the category you entered and does not check eligibility.",
        "te": "మీ కనెక్షన్ సీజనల్ బిల్లింగ్‌కు అర్హత కలిగి ఉందా, లేదా సరైన టారిఫ్ కేటగిరీలో ఉందా అనేది. మీరు నమోదు చేసిన కేటగిరీనే ఈ టూల్ తీసుకుంటుంది; అర్హతను తనిఖీ చేయదు.",
    },
    "cannot.item.10": {
        "en": "Whether the mill uses more electricity than it should. The tool compares a month only with the mill's own other months and uses no outside benchmark.",
        "te": "మిల్లు అవసరానికి మించి విద్యుత్ వాడుతోందా అనేది. ఈ టూల్ ఒక నెలను ఈ మిల్లు సొంత మిగతా నెలలతో మాత్రమే పోలుస్తుంది; బయటి ప్రమాణం ఏదీ వాడదు.",
    },
    "cannot.closing": {
        "en": "Before acting on anything here, confirm it with the DISCOM, your accountant or a licensed electrician.",
        "te": "ఇక్కడి ఏ విషయంపైనైనా చర్య తీసుకునే ముందు డిస్కమ్, మీ అకౌంటెంట్ లేదా లైసెన్స్ ఉన్న ఎలక్ట్రీషియన్‌తో నిర్ధారించుకోండి.",
    },
    # --- Printable summary: full sentences ---
    "summary.prepared_line": {
        "en": "Prepared from figures entered and confirmed by the user.",
        "te": "వినియోగదారు నమోదు చేసి నిర్ధారించిన సంఖ్యల ఆధారంగా తయారు చేయబడింది.",
    },
    "summary.periods": {
        "en": "{n} bill periods: {months}.",
        "te": "{n} బిల్ కాలాలు: {months}.",
    },
    "summary.missing": {
        "en": "Months with no bill loaded: {missing}.",
        "te": "బిల్లు లేని నెలలు: {missing}.",
    },
    "summary.missing_none": {
        "en": "All 12 calendar months have a bill.",
        "te": "12 నెలలకూ బిల్లులు ఉన్నాయి.",
    },
    "summary.tolerance": {
        "en": "A check matches when the two figures agree to within {tol_s}.",
        "te": "రెండు సంఖ్యల మధ్య తేడా {tol_s} లోపు ఉంటే తనిఖీ సరిపోయినట్టు.",
    },
    "summary.season_none": {
        "en": "No season was chosen, so no seasonal comparison is shown.",
        "te": "సీజన్ ఏదీ ఎంచుకోలేదు, కాబట్టి సీజనల్ పోలిక చూపించలేదు.",
    },
    "summary.tariff_note": {
        "en": "From our team's reading of the order for {fy}. \"Not yet\" means the value has not been checked against the order.",
        "te": "{fy} ఆర్డర్‌పై మా బృందం అవగాహన నుండి. \"ఇంకా లేదు\" అంటే ఆ విలువను ఆర్డర్‌తో సరిచూడలేదు.",
    },
    # --- Printable summary and local storage: more sentences ---
    "summary.see_sheet2": {
        "en": "See sheet 2 for what this tool cannot conclude.",
        "te": "ఈ టూల్ తేల్చి చెప్పలేని విషయాల కోసం షీట్ 2 చూడండి.",
    },
    "storage.note": {
        "en": "Bills you add are saved only on this computer, in a file in this tool's folder. Nothing is sent anywhere. Paddy milled and the milling charge are never saved.",
        "te": "మీరు చేర్చిన బిల్లులు ఈ కంప్యూటర్‌లో మాత్రమే, ఈ టూల్ ఫోల్డర్‌లోని ఒక ఫైల్‌లో సేవ్ అవుతాయి. ఎక్కడికీ పంపబడవు. మిల్లింగ్ చేసిన ధాన్యం, మిల్లింగ్ ఛార్జీ ఎప్పుడూ సేవ్ కావు.",
    },
    "storage.loaded": {
        "en": "{n} saved bills were loaded from this computer. Check and confirm them again before any figure is shown.",
        "te": "ఈ కంప్యూటర్‌లో సేవ్ అయిన {n} బిల్లులు లోడ్ అయ్యాయి. ఏ సంఖ్య చూపించే ముందు వాటిని మళ్లీ సరిచూసి నిర్ధారించండి.",
    },
    "storage.confirm_delete": {
        "en": "This deletes every saved bill from this computer. It cannot be undone.",
        "te": "ఇది ఈ కంప్యూటర్‌లో సేవ్ అయిన ప్రతి బిల్లునూ తొలగిస్తుంది. దీన్ని వెనక్కి తీసుకోలేము.",
    },
    "storage.deleted": {
        "en": "All saved bills have been deleted from this computer.",
        "te": "సేవ్ అయిన బిల్లులన్నీ ఈ కంప్యూటర్ నుండి తొలగించబడ్డాయి.",
    },
    # --- Page, form, review table and results: sentences, notes and messages ---
    "form.copy_note": {
        "en": "Copy each value exactly as printed on the bill. Leave a box empty if the bill does not show it. Fields marked * are required.",
        "te": "ప్రతి విలువను బిల్లులో ముద్రించినట్టే నమోదు చేయండి. బిల్లులో లేని విలువ బాక్స్‌ను ఖాళీగా వదిలేయండి. * గుర్తు ఉన్నవి తప్పనిసరి.",
    },
    "form.paddy_optional": {
        "en": "Paddy milled (quintals) is optional.",
        "te": "మిల్లింగ్ చేసిన ధాన్యం (క్వింటాళ్లు) ఐచ్ఛికం.",
    },
    "msg.nothing_typed": {
        "en": "Nothing was typed, so no bill was added.",
        "te": "ఏమీ టైప్ చేయలేదు, కాబట్టి బిల్లు చేర్చలేదు.",
    },
    "msg.csv_unreadable": {
        "en": "This file could not be read as a CSV: {detail}",
        "te": "ఈ ఫైల్‌ను CSV గా చదవలేకపోయాం: {detail}",
    },
    "msg.csv_not_loaded": {
        "en": "This file was not loaded. {reason}",
        "te": "ఈ ఫైల్ లోడ్ కాలేదు. {reason}",
    },
    "msg.csv_empty": {
        "en": "This file has no bills in it.",
        "te": "ఈ ఫైల్‌లో బిల్లులు లేవు.",
    },
    "msg.no_bills": {
        "en": "No bills yet. Add bills above.",
        "te": "ఇంకా బిల్లులు లేవు. పైన బిల్లులు చేర్చండి.",
    },
    "msg.bill_problem": {
        "en": "This bill cannot be used yet. {reason}",
        "te": "ఈ బిల్లును ఇంకా వాడలేము. {reason}",
    },
    "msg.nothing_calculated": {
        "en": "Nothing has been calculated. Results appear after you tick every bill as checked and press confirm. Any later change needs a fresh confirmation.",
        "te": "ఇంకా ఏ లెక్కా జరగలేదు. ప్రతి బిల్లును సరిచూసినట్టు టిక్ చేసి, నిర్ధారించిన తర్వాతే ఫలితాలు కనిపిస్తాయి. ఆ తర్వాత ఏ మార్పు చేసినా మళ్లీ నిర్ధారించాలి.",
    },
    "msg.choose_season": {
        "en": "Choose a start month and a length to see the yearly totals for that season.",
        "te": "ఆ సీజన్‌కు వార్షిక మొత్తాలు చూడటానికి మొదలయ్యే నెల, వ్యవధి ఎంచుకోండి.",
    },
    "msg.season_error": {
        "en": "The yearly comparison cannot be shown. {reason}",
        "te": "వార్షిక పోలికను చూపించలేము. {reason}",
    },
    "review.source_note": {
        "en": "Source shows where each value came from: typed, CSV, or extracted from a photo. A value you change here becomes 'typed'. Nothing is calculated until you press confirm.",
        "te": "ప్రతి విలువ ఎక్కడి నుండి వచ్చిందో 'మూలం' చూపిస్తుంది: టైప్ చేసినది, CSV, లేదా ఫోటో నుండి తీసినది. ఇక్కడ మీరు మార్చిన విలువ 'టైప్ చేసినది' అవుతుంది. మీరు నిర్ధారించే వరకు ఏ లెక్కా జరగదు.",
    },
    "review.bill_title": {
        "en": "Bill {n}: {month}",
        "te": "బిల్లు {n}: {month}",
    },
    "review.blank_lines": {
        "en": "Charge lines not entered: {fields}. A blank line is not treated as zero.",
        "te": "నమోదు చేయని ఛార్జీలు: {fields}. ఖాళీగా ఉన్న ఛార్జీని సున్నాగా తీసుకోము.",
    },
    "res.sr_note": {
        "en": "A month is flagged 'short run' when recorded demand is above the off-season floor and the units billed are below this percentage of (recorded demand × 24 hours × billing days). The team chose this threshold. It is not a tariff term and has no source page.",
        "te": "రికార్డ్ అయిన డిమాండ్ ఆఫ్-సీజన్ కనీస స్థాయి కంటే ఎక్కువగా ఉండి, బిల్ అయిన యూనిట్లు (రికార్డ్ అయిన డిమాండ్ × 24 గంటలు × బిల్ రోజులు) లో ఈ శాతం కంటే తక్కువగా ఉంటే ఆ నెలను 'కొద్దిసేపు రన్' గా గుర్తిస్తాం. ఈ పరిమితిని మా బృందం ఎంచుకుంది. ఇది టారిఫ్ పదం కాదు; దీనికి ఆధార పేజీ లేదు.",
    },
    "res.checks_note": {
        "en": "A check matches when the two figures agree to within {tol_s} (rounding). 'Not available' means a field the check needs was not entered. A mismatch is something to look at on the bill; it is not a finding of a billing error.",
        "te": "రెండు సంఖ్యల మధ్య తేడా {tol_s} లోపు (రౌండింగ్) ఉంటే తనిఖీ సరిపోయినట్టు. 'అందుబాటులో లేదు' అంటే ఆ తనిఖీకి కావాల్సిన విలువ నమోదు చేయలేదని అర్థం. సరిపోలకపోతే అది బిల్లులో ఒకసారి చూడాల్సిన విషయం మాత్రమే; బిల్లింగ్‌లో పొరపాటు ఉందని తేల్చినట్టు కాదు.",
    },
    "res.recompute_note": {
        "en": "Each bill is recomputed under the rules it was billed in: off-season rules if the bill is marked declared off-season, normal rules otherwise. 'Matches' means within ₹{tol:,.2f}. A difference means the printed charge does not match our reading of the tariff. It is not a finding of a billing error: our reading leaves out time-of-day rates, customer charge, excess-energy multipliers and any off-season minimum energy, and its values are not yet verified against the order.",
        "te": "ప్రతి బిల్లును అది బిల్ అయిన నిబంధనల ప్రకారమే మళ్లీ లెక్కిస్తాం: బిల్లులో ఆఫ్-సీజన్ డిక్లరేషన్ గుర్తు ఉంటే ఆఫ్-సీజన్ నిబంధనలు, లేకపోతే సాధారణ నిబంధనలు. 'సరిపోతోంది' అంటే తేడా ₹{tol:,.2f} లోపు. తేడా ఉంటే, ముద్రించిన ఛార్జీ మా టారిఫ్ అవగాహనతో సరిపోలడం లేదని అర్థం. బిల్లింగ్‌లో పొరపాటు ఉందని తేల్చినట్టు కాదు: మా లెక్కలో టైమ్-ఆఫ్-డే రేట్లు, కస్టమర్ ఛార్జీ, అదనపు యూనిట్లపై మల్టిప్లయర్లు, ఆఫ్-సీజన్‌లో కనీస యూనిట్ ఛార్జీ చేర్చలేదు; దాని విలువలను ఇంకా ఆర్డర్‌తో సరిచూడలేదు.",
    },
    "res.groups_note": {
        "en": "Standby: recorded demand at or below {floors} of contracted load or demand. Run: above it. Totals are kept apart so the fixed charge paid in standby months can be seen on its own. 'Short run' is our own indicator (threshold {sr_s}%), not a tariff term.",
        "te": "స్టాండ్‌బై: రికార్డ్ అయిన డిమాండ్ కాంట్రాక్ట్ లోడ్ లేదా డిమాండ్‌లో {floors} లేదా అంతకంటే తక్కువ. రన్: అంతకంటే ఎక్కువ. స్టాండ్‌బై నెలల్లో కట్టిన స్థిర ఛార్జీ విడిగా కనిపించేలా మొత్తాలను వేరుగా చూపిస్తున్నాం. 'కొద్దిసేపు రన్' మా సొంత సూచిక (పరిమితి {sr_s}%), టారిఫ్ పదం కాదు.",
    },
    "res.tonnage_note": {
        "en": "From the printed bill. Fixed = printed fixed charge ÷ quintals. Variable = (printed energy charge + duty + other levies) ÷ quintals. Units per quintal = units billed ÷ quintals. A month with no paddy milled entered gets no per-quintal figure; nothing is estimated.",
        "te": "ముద్రించిన బిల్లు నుండి. స్థిర = ముద్రించిన స్థిర ఛార్జీ ÷ క్వింటాళ్లు. మారే = (ముద్రించిన యూనిట్ ఛార్జీ + డ్యూటీ + ఇతర పన్నులు) ÷ క్వింటాళ్లు. క్వింటాల్‌కు యూనిట్లు = బిల్ అయిన యూనిట్లు ÷ క్వింటాళ్లు. మిల్లింగ్ చేసిన ధాన్యం నమోదు చేయని నెలకు క్వింటాల్ లెక్క ఉండదు; ఏదీ అంచనా వేయము.",
    },
    "res.trend_note": {
        "en": "Month-to-month trend of both per-quintal figures (₹ per quintal).",
        "te": "క్వింటాల్‌కు రెండు ఖర్చుల నెలవారీ ధోరణి (క్వింటాల్‌కు ₹).",
    },
    "res.trend_wait": {
        "en": "The month-to-month trend appears when at least 2 bill periods have paddy milled entered.",
        "te": "కనీసం 2 బిల్ కాలాలకు మిల్లింగ్ చేసిన ధాన్యం నమోదు చేస్తే నెలవారీ ధోరణి కనిపిస్తుంది.",
    },
    "res.unusual_note": {
        "en": "Flagging a month as unusual is our own indicator, not a tariff term. It looks only at units billed per quintal, and compares a month only with this mill's own other months. The rupee figures are not flagged: fixed cost per quintal rises whenever less paddy is milled.",
        "te": "ఒక నెలను అసాధారణంగా గుర్తించడం మా సొంత సూచిక, టారిఫ్ పదం కాదు. ఇది క్వింటాల్‌కు బిల్ అయిన యూనిట్లను మాత్రమే చూస్తుంది; ఒక నెలను ఈ మిల్లు సొంత మిగతా నెలలతోనే పోలుస్తుంది. రూపాయి లెక్కలను గుర్తించము: తక్కువ ధాన్యం మిల్లింగ్ అయినప్పుడల్లా క్వింటాల్‌కు స్థిర ఖర్చు పెరుగుతుంది.",
    },
    "res.both_note": {
        "en": "Fixed and energy charges only (₹), by our reading of the tariff. Bars are side by side, not added together.",
        "te": "స్థిర మరియు యూనిట్ ఛార్జీలు మాత్రమే (₹), మా టారిఫ్ అవగాహన ప్రకారం. బార్లు పక్కపక్కన ఉన్నాయి; కలిపి చూపలేదు.",
    },
    "res.season_note": {
        "en": "By our reading of the order, a season is a block of at least {lo} continuous months declared in advance. Season months are billed under normal rules and every other month as off-season. This tool does not pick or suggest a season.",
        "te": "మా టారిఫ్ అవగాహన ప్రకారం, సీజన్ అంటే ముందుగా డిక్లేర్ చేసిన, కనీసం {lo} వరుస నెలల కాలం. సీజన్ నెలలు సాధారణ నిబంధనల ప్రకారం, మిగతా నెలలన్నీ ఆఫ్-సీజన్‌గా బిల్ అవుతాయి. ఈ టూల్ సీజన్‌ను ఎంచుకోదు, సూచించదు.",
    },
    "res.summary_note": {
        "en": "For your accountant or electrician. It is in the language chosen above and uses the season chosen above. Paddy milled and per-quintal figures are included only if the box in the per-quintal section is ticked. Use the button inside the page to print it or save it as a PDF, or download the page.",
        "te": "మీ అకౌంటెంట్ లేదా ఎలక్ట్రీషియన్ కోసం. ఇది పైన ఎంచుకున్న భాషలో, పైన ఎంచుకున్న సీజన్‌తో ఉంటుంది. క్వింటాల్ విభాగంలోని బాక్స్ టిక్ చేస్తేనే మిల్లింగ్ చేసిన ధాన్యం, క్వింటాల్ లెక్కలు చేరుతాయి. పేజీలోని బటన్‌తో ప్రింట్ చేయండి లేదా PDF గా సేవ్ చేయండి; లేదా పేజీని డౌన్‌లోడ్ చేయండి.",
    },
    "tbl.na_missing": {
        "en": "not available (not entered: {fields})",
        "te": "అందుబాటులో లేదు (నమోదు చేయలేదు: {fields})",
    },
    "tbl.na_zero": {
        "en": "not available ({field} is zero)",
        "te": "అందుబాటులో లేదు ({field} సున్నా)",
    },
    "tbl.na_for": {
        "en": "not available ({what} not entered for: {months})",
        "te": "అందుబాటులో లేదు ({what} నమోదు చేయని నెలలు: {months})",
    },
    "tbl.higher_by": {
        "en": "HIGHER by ₹{amount:,.2f}",
        "te": "₹{amount:,.2f} ఎక్కువ",
    },
    "tbl.why_demand": {
        "en": "recorded demand {recorded_s} is above {pct_s}% of contracted ({limit_s})",
        "te": "రికార్డ్ అయిన డిమాండ్ {recorded_s}, కాంట్రాక్ట్‌లో {pct_s}% ({limit_s}) కంటే ఎక్కువ",
    },
    "tbl.why_units": {
        "en": "units {units_s} {unit} are above the break-even of {be_s} {unit}",
        "te": "యూనిట్లు {units_s} {unit}, బ్రేక్-ఈవెన్ {be_s} {unit} కంటే ఎక్కువ",
    },
    "tbl.partial": {
        "en": "PARTIAL: {n} of 12 months",
        "te": "పాక్షికం: {n} నెలలు (12 లో)",
    },
    "tbl.min_working": {
        "en": "minimum {working} (billed: {billed})",
        "te": "కనీసం {working} (బిల్ అయినవి: {billed})",
    },
    "tbl.tod_figures": {
        "en": "{status} (sum {sum_s} {unit}, billed {billed_s} {unit})",
        "te": "{status} (మొత్తం {sum_s} {unit}, బిల్ అయినవి {billed_s} {unit})",
    },
    "err.conn": {
        "en": "Connection type '{conn}' is not supported. Supported: {supported}.",
        "te": "కనెక్షన్ రకం '{conn}' ఈ టూల్ పరిధిలో లేదు. పరిధిలో ఉన్నవి: {supported}.",
    },
    "err.month": {
        "en": "Billing month '{month}' is not in the form YYYY-MM (for example 2026-07).",
        "te": "బిల్ నెల '{month}' YYYY-MM రూపంలో లేదు (ఉదాహరణకు 2026-07).",
    },
    "err.unit_missing": {
        "en": "Billing unit is missing. Enter the unit the bill charges energy on (kWh or kVAh), exactly as printed on the bill.",
        "te": "బిల్లింగ్ యూనిట్ నమోదు చేయలేదు. బిల్లులో యూనిట్ ఛార్జీ వేసిన యూనిట్‌ను (kWh లేదా kVAh) బిల్లులో ముద్రించినట్టే నమోదు చేయండి.",
    },
    "err.unit_unknown": {
        "en": "Billing unit '{unit}' is not recognised. Use kWh or kVAh, as printed on the bill.",
        "te": "బిల్లింగ్ యూనిట్ '{unit}' గుర్తించలేదు. బిల్లులో ముద్రించినట్టు kWh లేదా kVAh వాడండి.",
    },
    "err.unit_needed": {
        "en": "{conn} bills must be billed in {need}, but this bill says {unit}. This tool cannot check it.",
        "te": "{conn} బిల్లులు {need} లో బిల్ కావాలి, కానీ ఈ బిల్లులో {unit} ఉంది. ఈ టూల్ దీన్ని తనిఖీ చేయలేదు.",
    },
    "err.above_limit": {
        "en": "{conn} above {limit_s} kW contracted load is not supported yet (this bill: {contracted_s} kW).",
        "te": "{conn} లో {limit_s} kW కంటే ఎక్కువ కాంట్రాక్ట్ లోడ్ ఇంకా ఈ టూల్ పరిధిలో లేదు (ఈ బిల్లు: {contracted_s} kW).",
    },
    "err.days": {
        "en": "Number of billing days must be more than zero.",
        "te": "బిల్ రోజుల సంఖ్య సున్నా కంటే ఎక్కువ ఉండాలి.",
    },
    "err.contracted": {
        "en": "Contracted load/demand must be more than zero.",
        "te": "కాంట్రాక్ట్ లోడ్/డిమాండ్ సున్నా కంటే ఎక్కువ ఉండాలి.",
    },
    "err.negative": {
        "en": "Recorded demand and billed units cannot be negative.",
        "te": "రికార్డ్ అయిన డిమాండ్, బిల్ అయిన యూనిట్లు సున్నా కంటే తక్కువ ఉండకూడదు.",
    },
    "err.unknown_columns": {
        "en": "Unknown column(s): {columns}. Allowed columns: {allowed}.",
        "te": "తెలియని కాలమ్(లు): {columns}. అనుమతించిన కాలమ్‌లు: {allowed}.",
    },
    "err.missing_required": {
        "en": "Missing required value(s): {fields}. This tool does not fill gaps with a guess.",
        "te": "తప్పనిసరి విలువ(లు) లేవు: {fields}. ఈ టూల్ ఖాళీలను ఊహతో నింపదు.",
    },
    "err.not_bool": {
        "en": "'{field}' must be True or False, not '{value}'.",
        "te": "'{field}' విలువ True లేదా False కావాలి; '{value}' కాదు.",
    },
    "err.not_number": {
        "en": "'{field}' must be a number, not '{value}'.",
        "te": "'{field}' సంఖ్య కావాలి; '{value}' కాదు.",
    },
    "err.days_whole": {
        "en": "'{field}' must be a whole number, not '{value}'.",
        "te": "'{field}' పూర్ణ సంఖ్య కావాలి; '{value}' కాదు.",
    },
    "err.row": {
        "en": "Row {i} ({month}): {message}",
        "te": "వరుస {i} ({month}): {message}",
    },
    "err.row_plain": {
        "en": "Row {i}: {message}",
        "te": "వరుస {i}: {message}",
    },
    "err.season_start": {
        "en": "The season's start month must be a month from 1 (January) to 12 (December).",
        "te": "సీజన్ మొదలయ్యే నెల 1 (జనవరి) నుండి 12 (డిసెంబర్) మధ్య ఉండాలి.",
    },
    "err.season_whole": {
        "en": "The season's length must be a whole number of months.",
        "te": "సీజన్ వ్యవధి పూర్ణ సంఖ్యలో నెలలు కావాలి.",
    },
    "err.season_short": {
        "en": "A season must be at least {lo} continuous months. {length} is too short.",
        "te": "సీజన్ కనీసం {lo} వరుస నెలలు ఉండాలి. {length} చాలా తక్కువ.",
    },
    "err.season_long": {
        "en": "A season cannot be longer than 12 months.",
        "te": "సీజన్ 12 నెలల కంటే ఎక్కువ ఉండకూడదు.",
    },
    "err.same_month": {
        "en": "Two bills fall in the same calendar month ({a} and {b}). The yearly comparison needs one bill per month, at most 12 months.",
        "te": "రెండు బిల్లులు ఒకే నెలకు చెందినవి ({a}, {b}). వార్షిక పోలికకు నెలకు ఒక బిల్లు, గరిష్ఠంగా 12 నెలలు కావాలి.",
    },
    # --- Labels on the page ---
    "app.synthetic": {
        "en": "SYNTHETIC DATA: these bills are made up for demonstration. They are not a real mill's bills.",
        "te": "నమూనా (కృత్రిమ) డేటా: ఈ బిల్లులు ప్రదర్శన కోసం తయారు చేసినవి. ఇవి ఏ నిజమైన మిల్లు బిల్లులూ కావు.",
    },
}

WORDS = {
    # --- Names of checks, used in 'not available' sentences ---
    "what.split": {
        "en": "Bill split",
        "te": "బిల్లు విభజన",
    },
    "what.units": {
        "en": "Meter reading check",
        "te": "మీటర్ రీడింగ్ తనిఖీ",
    },
    "what.total": {
        "en": "Bill total check",
        "te": "బిల్లు మొత్తం తనిఖీ",
    },
    "what.pf": {
        "en": "Power factor",
        "te": "పవర్ ఫ్యాక్టర్",
    },
    # --- Names of bill fields, used in 'not entered' lists ---
    "field.prev_reading": {
        "en": "previous meter reading",
        "te": "గత మీటర్ రీడింగ్",
    },
    "field.pres_reading": {
        "en": "present meter reading",
        "te": "ప్రస్తుత మీటర్ రీడింగ్",
    },
    "field.mf": {
        "en": "multiplying factor",
        "te": "మల్టిప్లయింగ్ ఫ్యాక్టర్",
    },
    "field.kwh": {
        "en": "kWh consumed",
        "te": "kWh వినియోగం",
    },
    "field.kvah": {
        "en": "kVAh consumed",
        "te": "kVAh వినియోగం",
    },
    "field.fixed_chg": {
        "en": "fixed charge",
        "te": "స్థిర ఛార్జీ",
    },
    "field.energy_chg": {
        "en": "energy charge",
        "te": "యూనిట్ ఛార్జీ",
    },
    "field.duty": {
        "en": "electricity duty",
        "te": "విద్యుత్ డ్యూటీ",
    },
    "field.other_levies": {
        "en": "other levies",
        "te": "ఇతర పన్నులు",
    },
    "field.arrears": {
        "en": "arrears",
        "te": "బకాయిలు",
    },
    "field.late_fee": {
        "en": "late fee",
        "te": "ఆలస్య రుసుము",
    },
    "field.adjustments": {
        "en": "adjustments",
        "te": "సర్దుబాట్లు",
    },
    "field.total": {
        "en": "bill total",
        "te": "బిల్లు మొత్తం",
    },
    "field.quintals": {
        "en": "paddy milled (quintals)",
        "te": "మిల్లింగ్ చేసిన ధాన్యం (క్వింటాళ్లు)",
    },
    "field.tod_peak": {
        "en": "peak units",
        "te": "పీక్ యూనిట్లు",
    },
    "field.tod_offpeak": {
        "en": "off-peak units",
        "te": "ఆఫ్-పీక్ యూనిట్లు",
    },
    "field.tod_normal": {
        "en": "normal-hours units",
        "te": "సాధారణ గంటల యూనిట్లు",
    },
    # --- Month names ---
    "month.1": {
        "en": "January",
        "te": "జనవరి",
    },
    "month.2": {
        "en": "February",
        "te": "ఫిబ్రవరి",
    },
    "month.3": {
        "en": "March",
        "te": "మార్చి",
    },
    "month.4": {
        "en": "April",
        "te": "ఏప్రిల్",
    },
    "month.5": {
        "en": "May",
        "te": "మే",
    },
    "month.6": {
        "en": "June",
        "te": "జూన్",
    },
    "month.7": {
        "en": "July",
        "te": "జూలై",
    },
    "month.8": {
        "en": "August",
        "te": "ఆగస్టు",
    },
    "month.9": {
        "en": "September",
        "te": "సెప్టెంబర్",
    },
    "month.10": {
        "en": "October",
        "te": "అక్టోబర్",
    },
    "month.11": {
        "en": "November",
        "te": "నవంబర్",
    },
    "month.12": {
        "en": "December",
        "te": "డిసెంబర్",
    },
    # --- Standby / run ---
    "group_label.standby": {
        "en": "Standby months",
        "te": "స్టాండ్‌బై నెలలు",
    },
    "group_label.run": {
        "en": "Run months",
        "te": "రన్ నెలలు",
    },
    # --- Billing rules a bill was recomputed under ---
    "mode.normal": {
        "en": "normal",
        "te": "సాధారణ",
    },
    "mode.off": {
        "en": "off-season",
        "te": "ఆఫ్-సీజన్",
    },
    # --- Time-of-day periods ---
    "tod.tod_peak": {
        "en": "peak",
        "te": "పీక్",
    },
    "tod.tod_offpeak": {
        "en": "off-peak",
        "te": "ఆఫ్-పీక్",
    },
    "tod.tod_normal": {
        "en": "normal hours",
        "te": "సాధారణ గంటలు",
    },
    # --- Labels on the page that carry Telugu ---
    "ui.language": {
        "en": "Language",
        "te": "భాష",
    },
    "ui.glossary_title": {
        "en": "What the terms mean",
        "te": "పదాల అర్థాలు",
    },
    "ui.term": {
        "en": "Term",
        "te": "పదం",
    },
    "ui.meaning": {
        "en": "Meaning",
        "te": "అర్థం",
    },
    "ui.choose": {
        "en": "Choose an option",
        "te": "ఒకటి ఎంచుకోండి",
    },
    "ui.include_tonnage": {
        "en": "Include paddy milled and cost per quintal in the printable summary",
        "te": "ప్రింట్ సారాంశంలో ధాన్యం, క్వింటాల్‌కు ఖర్చు వివరాలు చేర్చు",
    },
    # --- Printable summary: headings, column headers, cell words ---
    "sum.title": {
        "en": "VyayaDrishti: electricity bill check-up summary",
        "te": "వ్యయదృష్టి: విద్యుత్ బిల్లు తనిఖీ సారాంశం",
    },
    "sum.prepared_on": {
        "en": "Prepared on",
        "te": "తయారు చేసిన తేదీ",
    },
    "sum.print": {
        "en": "Print or save as PDF",
        "te": "ప్రింట్ చేయండి లేదా PDF గా సేవ్ చేయండి",
    },
    "sum.h_periods": {
        "en": "Bill periods covered",
        "te": "ఈ సారాంశంలోని బిల్ కాలాలు",
    },
    "sum.h_checks": {
        "en": "Checks on each bill",
        "te": "ప్రతి బిల్లుపై తనిఖీలు",
    },
    "sum.h_groups": {
        "en": "Standby months and run months",
        "te": "స్టాండ్‌బై నెలలు, రన్ నెలలు",
    },
    "sum.h_season": {
        "en": "Seasonal declaration: the season the user chose",
        "te": "సీజనల్ డిక్లరేషన్: వినియోగదారు ఎంచుకున్న సీజన్",
    },
    "sum.h_tariff": {
        "en": "Tariff values used",
        "te": "వాడిన టారిఫ్ విలువలు",
    },
    "sum.h_tonnage": {
        "en": "Paddy milled and electricity per quintal (included at the user's choice)",
        "te": "మిల్లింగ్ చేసిన ధాన్యం, క్వింటాల్‌కు విద్యుత్ (వినియోగదారు ఎంపికపై చేర్చారు)",
    },
    "sum.col_month": {
        "en": "Month",
        "te": "నెల",
    },
    "sum.col_units": {
        "en": "Units billed",
        "te": "బిల్ అయిన యూనిట్లు",
    },
    "sum.col_reading": {
        "en": "Meter reading × MF vs billed units",
        "te": "మీటర్ రీడింగ్ × MF, బిల్ అయిన యూనిట్లతో పోలిక",
    },
    "sum.col_total": {
        "en": "Charge lines vs printed total",
        "te": "ఛార్జీల మొత్తం, ముద్రించిన బిల్లు మొత్తంతో పోలిక",
    },
    "sum.col_gap": {
        "en": "Unexplained amount (₹)",
        "te": "వివరణ లేని తేడా (₹)",
    },
    "sum.col_pf": {
        "en": "Power factor",
        "te": "పవర్ ఫ్యాక్టర్",
    },
    "sum.match": {
        "en": "matches",
        "te": "సరిపోతోంది",
    },
    "sum.mismatch": {
        "en": "does not match",
        "te": "సరిపోలడం లేదు",
    },
    "sum.na": {
        "en": "not available",
        "te": "అందుబాటులో లేదు",
    },
    "sum.not_entered": {
        "en": "not entered",
        "te": "నమోదు చేయలేదు",
    },
    "sum.is_zero": {
        "en": "is zero",
        "te": "సున్నా",
    },
    "sum.col_group": {
        "en": "Months",
        "te": "నెలలు",
    },
    "sum.col_count": {
        "en": "Number",
        "te": "సంఖ్య",
    },
    "sum.col_which": {
        "en": "Which months",
        "te": "ఏ నెలలు",
    },
    "sum.col_fixed_printed": {
        "en": "Printed fixed charges (₹)",
        "te": "ముద్రించిన స్థిర ఛార్జీలు (₹)",
    },
    "sum.col_energy_printed": {
        "en": "Printed energy charges (₹)",
        "te": "ముద్రించిన యూనిట్ ఛార్జీలు (₹)",
    },
    "sum.none": {
        "en": "none",
        "te": "ఏవీ లేవు",
    },
    "sum.not_entered_for": {
        "en": "not entered for",
        "te": "నమోదు చేయని నెలలు",
    },
    "sum.col_conn": {
        "en": "Connection",
        "te": "కనెక్షన్",
    },
    "sum.col_rule": {
        "en": "Rule",
        "te": "నిబంధన",
    },
    "sum.col_value": {
        "en": "Value",
        "te": "విలువ",
    },
    "sum.col_page": {
        "en": "Source page",
        "te": "ఆధార పేజీ",
    },
    "sum.col_verified": {
        "en": "Verified",
        "te": "సరిచూశారా",
    },
    "sum.yes": {
        "en": "yes",
        "te": "అవును",
    },
    "sum.not_yet": {
        "en": "not yet",
        "te": "ఇంకా లేదు",
    },
    "sum.page_none": {
        "en": "page not recorded",
        "te": "పేజీ నమోదు కాలేదు",
    },
    "sum.assumption_source": {
        "en": "our assumption, not from the order",
        "te": "మా ఊహ, ఆర్డర్ నుండి కాదు",
    },
    "sum.conn_all": {
        "en": "all",
        "te": "అన్నీ",
    },
    "sum.col_paddy": {
        "en": "Paddy milled (quintals)",
        "te": "మిల్లింగ్ చేసిన ధాన్యం (క్వింటాళ్లు)",
    },
    "sum.col_fixed_q": {
        "en": "Fixed ₹ per quintal",
        "te": "క్వింటాల్‌కు స్థిర ₹",
    },
    "sum.col_var_q": {
        "en": "Variable ₹ per quintal",
        "te": "క్వింటాల్‌కు మారే ₹",
    },
    "sum.col_units_q": {
        "en": "Units per quintal",
        "te": "క్వింటాల్‌కు యూనిట్లు",
    },
    "sum.col_standby": {
        "en": "Standby cost ₹ (fixed / variable)",
        "te": "స్టాండ్‌బై ఖర్చు ₹ (స్థిర / మారే)",
    },
    "sum.col_pct": {
        "en": "Electricity as % of milling charge",
        "te": "మిల్లింగ్ ఛార్జీలో విద్యుత్ %",
    },
    # --- Tariff rules, as listed in the tariff config (English copied from engine.py) ---
    "rule.LT.max_contracted": {
        "en": "Largest contracted load (kW) this tool covers",
        "te": "ఈ టూల్ పరిధిలోని గరిష్ఠ కాంట్రాక్ట్ లోడ్ (kW)",
    },
    "rule.LT.demand_rate": {
        "en": "Fixed charge, Rs per kW",
        "te": "స్థిర ఛార్జీ, kW కు రూ.",
    },
    "rule.LT.floor": {
        "en": "Billing demand floor, share of contracted load",
        "te": "బిల్లింగ్ డిమాండ్ కనీస స్థాయి, కాంట్రాక్ట్ లోడ్‌లో వాటా",
    },
    "rule.LT.energy": {
        "en": "Energy charge, Rs per unit",
        "te": "యూనిట్ ఛార్జీ, యూనిట్‌కు రూ.",
    },
    "rule.LT.demand_rate_off": {
        "en": "Off-season fixed charge, Rs per kW",
        "te": "ఆఫ్-సీజన్ స్థిర ఛార్జీ, kW కు రూ.",
    },
    "rule.LT.floor_off": {
        "en": "Off-season billing demand floor, share of contracted load",
        "te": "ఆఫ్-సీజన్ బిల్లింగ్ డిమాండ్ కనీస స్థాయి, కాంట్రాక్ట్ లోడ్‌లో వాటా",
    },
    "rule.LT.energy_off": {
        "en": "Off-season energy charge, Rs per unit",
        "te": "ఆఫ్-సీజన్ యూనిట్ ఛార్జీ, యూనిట్‌కు రూ.",
    },
    "rule.HT11.demand_rate": {
        "en": "Demand charge, Rs per kVA",
        "te": "డిమాండ్ ఛార్జీ, kVA కు రూ.",
    },
    "rule.HT11.floor": {
        "en": "Billing demand floor, share of contracted demand",
        "te": "బిల్లింగ్ డిమాండ్ కనీస స్థాయి, కాంట్రాక్ట్ డిమాండ్‌లో వాటా",
    },
    "rule.HT11.energy": {
        "en": "Energy charge, Rs per kVAh, normal hours",
        "te": "యూనిట్ ఛార్జీ, kVAh కు రూ., సాధారణ గంటలు",
    },
    "rule.HT11.min_units_per_kva": {
        "en": "Minimum energy, kVAh per kVA of billing demand",
        "te": "కనీస యూనిట్లు, బిల్లింగ్ డిమాండ్‌లో ప్రతి kVA కు kVAh",
    },
    "rule.HT11.excess_multiplier": {
        "en": "Demand-rate multiple on demand above contracted",
        "te": "కాంట్రాక్ట్ కంటే ఎక్కువ డిమాండ్‌పై డిమాండ్ రేటుకు గుణకం",
    },
    "rule.HT11.demand_rate_off": {
        "en": "Off-season demand charge, Rs per kVA",
        "te": "ఆఫ్-సీజన్ డిమాండ్ ఛార్జీ, kVA కు రూ.",
    },
    "rule.HT11.floor_off": {
        "en": "Off-season billing demand floor, share of contracted demand",
        "te": "ఆఫ్-సీజన్ బిల్లింగ్ డిమాండ్ కనీస స్థాయి, కాంట్రాక్ట్ డిమాండ్‌లో వాటా",
    },
    "rule.HT11.energy_off": {
        "en": "Off-season energy charge, Rs per kVAh",
        "te": "ఆఫ్-సీజన్ యూనిట్ ఛార్జీ, kVAh కు రూ.",
    },
    "rule.all.min_months": {
        "en": "Shortest season that can be declared, continuous months",
        "te": "డిక్లేర్ చేయగల అతి చిన్న సీజన్, వరుస నెలలు",
    },
    "rule.note.1": {
        "en": "ASSUMPTION: for a bill month outside FY 2026-27 (April 2026 to March 2027) the same rates are used; rates assumed unchanged",
        "te": "ఊహ: FY 2026-27 (ఏప్రిల్ 2026 నుండి మార్చి 2027) బయటి బిల్ నెలకు అవే రేట్లు వాడాం; రేట్లు మారలేదని అనుకున్నాం",
    },
    "rule.note.2": {
        "en": "The season is declared in advance; every month outside it is billed as off-season",
        "te": "సీజన్‌ను ముందుగానే డిక్లేర్ చేయాలి; దాని బయటి ప్రతి నెలా ఆఫ్-సీజన్‌గా బిల్ అవుతుంది",
    },
    "rule.note.3": {
        "en": "A change of season needs one month's notice",
        "te": "సీజన్ మార్పుకు ఒక నెల ముందు నోటీసు అవసరం",
    },
    "rule.note.4": {
        "en": "A change of season is allowed twice a year",
        "te": "సీజన్ మార్పు ఏడాదికి రెండుసార్లు అనుమతి",
    },
    "rule.note.5": {
        "en": "Tariffs exclude electricity duty, FPPCA and true-up (these are read from each bill, never computed)",
        "te": "టారిఫ్‌లలో విద్యుత్ డ్యూటీ, FPPCA, ట్రూ-అప్ చేరవు (వీటిని ప్రతి బిల్లు నుండి తీసుకుంటాం, లెక్కించము)",
    },
    # --- More summary and page labels ---
    "sum.sheet1": {
        "en": "Sheet 1 of 2: the figures",
        "te": "షీట్ 1 / 2: సంఖ్యలు",
    },
    "sum.sheet2": {
        "en": "Sheet 2 of 2: the basis",
        "te": "షీట్ 2 / 2: ఆధారం",
    },
    "sum.h_limits": {
        "en": "What this comparison cannot tell you",
        "te": "ఈ పోలిక చెప్పలేని విషయాలు",
    },
    "ui.delete_all": {
        "en": "Delete all saved bills",
        "te": "సేవ్ అయిన బిల్లులన్నీ తొలగించు",
    },
    "ui.delete_yes": {
        "en": "Yes, delete everything",
        "te": "అవును, అన్నీ తొలగించు",
    },
    "ui.cancel": {
        "en": "Cancel",
        "te": "రద్దు",
    },
    # --- Page headings, buttons, table headers and table cell words ---
    "page.title": {
        "en": "VyayaDrishti (Cost Vision)",
        "te": "వ్యయదృష్టి",
    },
    "page.h_add": {
        "en": "1. Add bills",
        "te": "1. బిల్లులు చేర్చండి",
    },
    "page.tab_csv": {
        "en": "Upload a CSV file",
        "te": "CSV ఫైల్ అప్‌లోడ్ చేయండి",
    },
    "page.tab_form": {
        "en": "Type a bill",
        "te": "బిల్లు టైప్ చేయండి",
    },
    "page.uploader": {
        "en": "Bills (CSV)",
        "te": "బిల్లులు (CSV)",
    },
    "page.add_csv": {
        "en": "Add the bills in this file",
        "te": "ఈ ఫైల్‌లోని బిల్లులు చేర్చు",
    },
    "page.load_sample": {
        "en": "Load the synthetic sample file",
        "te": "నమూనా (కృత్రిమ) ఫైల్ లోడ్ చేయి",
    },
    "page.add_typed": {
        "en": "Add this bill to the review table",
        "te": "ఈ బిల్లును సమీక్ష పట్టికలో చేర్చు",
    },
    "page.h_review": {
        "en": "2. Review every field, then confirm",
        "te": "2. ప్రతి విలువను సరిచూసి, నిర్ధారించండి",
    },
    "page.h_results": {
        "en": "3. Results",
        "te": "3. ఫలితాలు",
    },
    "review.month_missing": {
        "en": "month not entered",
        "te": "నెల నమోదు చేయలేదు",
    },
    "review.col_field": {
        "en": "Field",
        "te": "అంశం",
    },
    "review.col_value": {
        "en": "Value",
        "te": "విలువ",
    },
    "review.col_source": {
        "en": "Source",
        "te": "మూలం",
    },
    "review.checked": {
        "en": "I have checked every field of this bill against the printed bill",
        "te": "ఈ బిల్లులోని ప్రతి విలువను ముద్రించిన బిల్లుతో సరిచూశాను",
    },
    "review.zero_button": {
        "en": "Set blank charge lines to 0 (not printed on this bill)",
        "te": "ఖాళీ ఛార్జీలను 0 గా పెట్టు (ఈ బిల్లులో ముద్రించలేదు)",
    },
    "review.remove": {
        "en": "Remove this bill",
        "te": "ఈ బిల్లును తీసివేయి",
    },
    "review.confirm": {
        "en": "Confirm all bills and calculate",
        "te": "అన్ని బిల్లులు నిర్ధారించి, లెక్కించు",
    },
    "src.typed": {
        "en": "typed",
        "te": "టైప్ చేసినది",
    },
    "src.CSV": {
        "en": "CSV",
        "te": "CSV",
    },
    "src.extracted": {
        "en": "extracted",
        "te": "ఫోటో నుండి తీసినది",
    },
    "src.not_entered": {
        "en": "not entered",
        "te": "నమోదు చేయలేదు",
    },
    "res.sr_setting": {
        "en": "Short-run indicator setting (our own indicator, not from the tariff)",
        "te": "కొద్దిసేపు రన్ సూచిక సెట్టింగ్ (మా సొంత సూచిక, టారిఫ్ నుండి కాదు)",
    },
    "res.sr_input": {
        "en": "Short-run threshold (%)",
        "te": "కొద్దిసేపు రన్ పరిమితి (%)",
    },
    "res.h_recompute": {
        "en": "Printed charges beside our reading of the tariff",
        "te": "ముద్రించిన ఛార్జీలు, మా టారిఫ్ అవగాహన పక్కపక్కన",
    },
    "res.h_tonnage": {
        "en": "Electricity cost per quintal of paddy milled (optional)",
        "te": "మిల్లింగ్ చేసిన ధాన్యం క్వింటాల్‌కు విద్యుత్ ఖర్చు (ఐచ్ఛికం)",
    },
    "res.milling_input": {
        "en": "Milling charge you are paid, ₹ per quintal (optional; no rate is built in)",
        "te": "మీకు వచ్చే మిల్లింగ్ ఛార్జీ, క్వింటాల్‌కు ₹ (ఐచ్ఛికం; టూల్‌లో ఏ రేటూ ముందే పెట్టలేదు)",
    },
    "res.h_both": {
        "en": "Normal vs off-season billing, month by month",
        "te": "సాధారణ, ఆఫ్-సీజన్ బిల్లింగ్: నెలవారీగా",
    },
    "res.chart_normal": {
        "en": "Normal billing",
        "te": "సాధారణ బిల్లింగ్",
    },
    "res.chart_off": {
        "en": "Off-season billing",
        "te": "ఆఫ్-సీజన్ బిల్లింగ్",
    },
    "res.h_season": {
        "en": "Seasonal declaration: totals for a season you choose",
        "te": "సీజనల్ డిక్లరేషన్: మీరు ఎంచుకున్న సీజన్‌కు మొత్తాలు",
    },
    "res.season_start": {
        "en": "Season starts in",
        "te": "సీజన్ మొదలయ్యే నెల",
    },
    "res.season_len": {
        "en": "Season length (continuous months)",
        "te": "సీజన్ వ్యవధి (వరుస నెలలు)",
    },
    "res.h_each": {
        "en": "Each bill explained",
        "te": "ప్రతి బిల్లు వివరణ",
    },
    "res.h_summary": {
        "en": "Printable summary (two sheets)",
        "te": "ప్రింట్ సారాంశం (రెండు షీట్లు)",
    },
    "res.download": {
        "en": "Download the summary page (HTML)",
        "te": "సారాంశం పేజీని డౌన్‌లోడ్ చేయి (HTML)",
    },
    "res.show_summary": {
        "en": "Show the summary page",
        "te": "సారాంశం పేజీని చూపించు",
    },
    "res.h_tariff": {
        "en": "Tariff values used (source page and verification status)",
        "te": "వాడిన టారిఫ్ విలువలు (ఆధార పేజీ, సరిచూసిన స్థితి)",
    },
    "tbl.verified_long": {
        "en": "Verified against the order",
        "te": "ఆర్డర్‌తో సరిచూశారా",
    },
    "tbl.from_readings": {
        "en": "From readings",
        "te": "రీడింగ్‌ల ప్రకారం",
    },
    "tbl.billed": {
        "en": "Billed",
        "te": "బిల్ అయినవి",
    },
    "tbl.sum_lines": {
        "en": "Sum of charge lines (₹)",
        "te": "ఛార్జీల మొత్తం (₹)",
    },
    "tbl.printed_total": {
        "en": "Printed total (₹)",
        "te": "ముద్రించిన బిల్లు మొత్తం (₹)",
    },
    "tbl.pf_long": {
        "en": "Power factor (kWh ÷ kVAh)",
        "te": "పవర్ ఫ్యాక్టర్ (kWh ÷ kVAh)",
    },
    "tbl.type": {
        "en": "Type",
        "te": "రకం",
    },
    "tbl.type_standby": {
        "en": "standby",
        "te": "స్టాండ్‌బై",
    },
    "tbl.type_run": {
        "en": "run",
        "te": "రన్",
    },
    "tbl.normal": {
        "en": "Normal billing (₹)",
        "te": "సాధారణ బిల్లింగ్ (₹)",
    },
    "tbl.off": {
        "en": "Off-season billing (₹)",
        "te": "ఆఫ్-సీజన్ బిల్లింగ్ (₹)",
    },
    "tbl.diff": {
        "en": "Difference (₹)",
        "te": "తేడా (₹)",
    },
    "tbl.off_would": {
        "en": "Off-season billing would be",
        "te": "ఆఫ్-సీజన్ బిల్లింగ్ ఇలా ఉండేది",
    },
    "tbl.lower": {
        "en": "lower",
        "te": "తక్కువ",
    },
    "tbl.higher": {
        "en": "higher",
        "te": "ఎక్కువ",
    },
    "tbl.higher_caps": {
        "en": "HIGHER",
        "te": "ఎక్కువ",
    },
    "tbl.same": {
        "en": "the same",
        "te": "సమానం",
    },
    "tbl.short_run": {
        "en": "Short run (our own indicator)",
        "te": "కొద్దిసేపు రన్ (మా సొంత సూచిక)",
    },
    "tbl.no": {
        "en": "no",
        "te": "కాదు",
    },
    "tbl.billed_as": {
        "en": "Billed as",
        "te": "బిల్ అయ్యే విధం",
    },
    "tbl.in_season": {
        "en": "season (normal rules)",
        "te": "సీజన్ (సాధారణ నిబంధనలు)",
    },
    "tbl.off_season": {
        "en": "off-season",
        "te": "ఆఫ్-సీజన్",
    },
    "tbl.marked_off": {
        "en": "Bill marked declared off-season",
        "te": "బిల్లులో ఆఫ్-సీజన్ డిక్లరేషన్ గుర్తు",
    },
    "tbl.chosen": {
        "en": "Under your chosen season (₹)",
        "te": "మీరు ఎంచుకున్న సీజన్‌లో (₹)",
    },
    "tbl.higher_month": {
        "en": "Off-season month that comes out HIGHER",
        "te": "ఎక్కువ అయ్యే ఆఫ్-సీజన్ నెల",
    },
    "tbl.reason": {
        "en": "Reason",
        "te": "కారణం",
    },
    "tbl.extra_fixed": {
        "en": "Extra fixed charge from the run, off-season billing (₹)",
        "te": "ఆ రన్ వల్ల అదనపు స్థిర ఛార్జీ, ఆఫ్-సీజన్ బిల్లింగ్‌లో (₹)",
    },
    "tbl.covers": {
        "en": "Yearly total covers",
        "te": "వార్షిక మొత్తం పరిధి",
    },
    "tbl.full_year": {
        "en": "12 months",
        "te": "12 నెలలు",
    },
    "tbl.no_decl": {
        "en": "No declaration (₹)",
        "te": "డిక్లరేషన్ లేకుండా (₹)",
    },
    "tbl.decl": {
        "en": "Season declared as chosen (₹)",
        "te": "ఎంచుకున్న సీజన్ డిక్లేర్ చేస్తే (₹)",
    },
    "tbl.total_is": {
        "en": "With the season declared, the total is",
        "te": "సీజన్ డిక్లేర్ చేస్తే మొత్తం",
    },
    "tbl.g_standby": {
        "en": "Standby",
        "te": "స్టాండ్‌బై",
    },
    "tbl.g_run": {
        "en": "Run",
        "te": "రన్",
    },
    "tbl.n_months": {
        "en": "Number of months",
        "te": "నెలల సంఖ్య",
    },
    "tbl.fixed_reading": {
        "en": "Fixed charge by our reading, normal billing (₹)",
        "te": "మా టారిఫ్ అవగాహన ప్రకారం స్థిర ఛార్జీ, సాధారణ బిల్లింగ్ (₹)",
    },
    "tbl.energy_reading": {
        "en": "Energy charge by our reading, normal billing (₹)",
        "te": "మా టారిఫ్ అవగాహన ప్రకారం యూనిట్ ఛార్జీ, సాధారణ బిల్లింగ్ (₹)",
    },
    "tbl.mismatch_tariff": {
        "en": "does not match our reading of the tariff",
        "te": "మా టారిఫ్ అవగాహనతో సరిపోలడం లేదు",
    },
    "tbl.outside_year": {
        "en": "outside the tariff year in our config; rates assumed unchanged, not verified",
        "te": "మా కాన్ఫిగ్‌లోని టారిఫ్ సంవత్సరం బయట; రేట్లు మారలేదని అనుకున్నాం, నిర్ధారించలేదు",
    },
    "tbl.within_year": {
        "en": "within FY in our config",
        "te": "మా కాన్ఫిగ్‌లోని టారిఫ్ సంవత్సరంలో",
    },
    "tbl.recomputed_under": {
        "en": "Recomputed under",
        "te": "మళ్లీ లెక్కించిన నిబంధనలు",
    },
    "tbl.rules_off": {
        "en": "off-season rules (bill marked declared off-season)",
        "te": "ఆఫ్-సీజన్ నిబంధనలు (బిల్లులో ఆఫ్-సీజన్ డిక్లరేషన్ గుర్తు ఉంది)",
    },
    "tbl.rules_normal": {
        "en": "normal rules",
        "te": "సాధారణ నిబంధనలు",
    },
    "tbl.tariff_year": {
        "en": "Tariff year",
        "te": "టారిఫ్ సంవత్సరం",
    },
    "tbl.fixed_working": {
        "en": "Fixed: billing demand × rate",
        "te": "స్థిర: బిల్లింగ్ డిమాండ్ × రేటు",
    },
    "tbl.fixed_ours": {
        "en": "Fixed by our reading (₹)",
        "te": "మా టారిఫ్ అవగాహన ప్రకారం స్థిర (₹)",
    },
    "tbl.fixed_printed": {
        "en": "Fixed printed (₹)",
        "te": "ముద్రించిన స్థిర (₹)",
    },
    "tbl.fixed_result": {
        "en": "Fixed charge",
        "te": "స్థిర ఛార్జీ",
    },
    "tbl.fixed_diff": {
        "en": "Fixed difference (₹)",
        "te": "స్థిర ఛార్జీలో తేడా (₹)",
    },
    "tbl.energy_working": {
        "en": "Energy: units × rate",
        "te": "యూనిట్ ఛార్జీ: యూనిట్లు × రేటు",
    },
    "tbl.energy_ours": {
        "en": "Energy by our reading (₹)",
        "te": "మా టారిఫ్ అవగాహన ప్రకారం యూనిట్ ఛార్జీ (₹)",
    },
    "tbl.energy_printed": {
        "en": "Energy printed (₹)",
        "te": "ముద్రించిన యూనిట్ ఛార్జీ (₹)",
    },
    "tbl.energy_result": {
        "en": "Energy charge",
        "te": "యూనిట్ ఛార్జీ",
    },
    "tbl.energy_diff": {
        "en": "Energy difference (₹)",
        "te": "యూనిట్ ఛార్జీలో తేడా (₹)",
    },
    "tbl.tod_entered": {
        "en": "Time-of-day units entered",
        "te": "టైమ్-ఆఫ్-డే యూనిట్లు నమోదు చేశారా",
    },
    "tbl.tod_yes": {
        "en": "yes: time-of-day billing applies, not modelled",
        "te": "అవును: టైమ్-ఆఫ్-డే బిల్లింగ్ వర్తిస్తుంది, ఈ లెక్కలో లేదు",
    },
    "tbl.tod_vs": {
        "en": "Time-of-day units vs billed units",
        "te": "టైమ్-ఆఫ్-డే యూనిట్లు, బిల్ అయిన యూనిట్లతో పోలిక",
    },
    "tbl.tod_none": {
        "en": "no time-of-day units entered",
        "te": "టైమ్-ఆఫ్-డే యూనిట్లు నమోదు చేయలేదు",
    },
    "tbl.standby_see": {
        "en": "standby month: see standby cost",
        "te": "స్టాండ్‌బై నెల: స్టాండ్‌బై ఖర్చు చూడండి",
    },
    "tbl.na_paddy_zero": {
        "en": "not available (paddy milled is entered as zero)",
        "te": "అందుబాటులో లేదు (మిల్లింగ్ చేసిన ధాన్యం సున్నాగా నమోదైంది)",
    },
    "tbl.fixed_q": {
        "en": "Fixed cost per quintal (₹)",
        "te": "క్వింటాల్‌కు స్థిర ఖర్చు (₹)",
    },
    "tbl.var_q": {
        "en": "Variable cost per quintal (₹)",
        "te": "క్వింటాల్‌కు మారే ఖర్చు (₹)",
    },
    "tbl.units_q": {
        "en": "Units billed per quintal",
        "te": "క్వింటాల్‌కు బిల్ అయిన యూనిట్లు",
    },
    "tbl.standby_fixed": {
        "en": "Standby cost: fixed (₹)",
        "te": "స్టాండ్‌బై ఖర్చు: స్థిర (₹)",
    },
    "tbl.standby_var": {
        "en": "Standby cost: variable (₹)",
        "te": "స్టాండ్‌బై ఖర్చు: మారే (₹)",
    },
    "tbl.elec_q": {
        "en": "Electricity per quintal (₹)",
        "te": "క్వింటాల్‌కు విద్యుత్ (₹)",
    },
    "tbl.milling": {
        "en": "Milling charge you entered (₹ per quintal)",
        "te": "మీరు నమోదు చేసిన మిల్లింగ్ ఛార్జీ (క్వింటాల్‌కు ₹)",
    },
    "field.month": {
        "en": "billing month",
        "te": "బిల్ నెల",
    },
    "field.days": {
        "en": "billing days",
        "te": "బిల్ రోజులు",
    },
    "field.conn": {
        "en": "connection type",
        "te": "కనెక్షన్ రకం",
    },
    "field.contracted": {
        "en": "contracted load or demand",
        "te": "కాంట్రాక్ట్ లోడ్ లేదా డిమాండ్",
    },
    "field.recorded": {
        "en": "recorded demand",
        "te": "రికార్డ్ అయిన డిమాండ్",
    },
    "field.units": {
        "en": "billed units",
        "te": "బిల్ అయిన యూనిట్లు",
    },
    "field.billing_unit": {
        "en": "billing unit",
        "te": "బిల్లింగ్ యూనిట్",
    },
    "field.declared_off": {
        "en": "declared off-season",
        "te": "ఆఫ్-సీజన్ డిక్లరేషన్",
    },
    "field.synthetic": {
        "en": "made-up demo data",
        "te": "నమూనా (కృత్రిమ) డేటా",
    },
    # --- Field labels in the form and the review table (CSV column names stay English) ---
    "label.month": {
        "en": "Billing month (YYYY-MM)",
        "te": "బిల్ నెల (YYYY-MM)",
    },
    "label.days": {
        "en": "Billing days",
        "te": "బిల్ రోజులు",
    },
    "label.conn": {
        "en": "Connection type (LT or HT11)",
        "te": "కనెక్షన్ రకం (LT లేదా HT11)",
    },
    "label.contracted": {
        "en": "Contracted load (kW) / demand (kVA)",
        "te": "కాంట్రాక్ట్ లోడ్ (kW) / కాంట్రాక్ట్ డిమాండ్ (kVA)",
    },
    "label.recorded": {
        "en": "Recorded maximum demand",
        "te": "రికార్డ్ అయిన గరిష్ఠ డిమాండ్",
    },
    "label.units": {
        "en": "Billed units (quantity energy is charged on)",
        "te": "బిల్ అయిన యూనిట్లు (యూనిట్ ఛార్జీ వేసిన పరిమాణం)",
    },
    "label.billing_unit": {
        "en": "Billing unit (kWh or kVAh)",
        "te": "బిల్లింగ్ యూనిట్ (kWh లేదా kVAh)",
    },
    "label.declared_off": {
        "en": "Declared off-season (True/False)",
        "te": "ఆఫ్-సీజన్ డిక్లరేషన్ ఉందా (True/False)",
    },
    "label.prev_reading": {
        "en": "Previous meter reading",
        "te": "గత మీటర్ రీడింగ్",
    },
    "label.pres_reading": {
        "en": "Present meter reading",
        "te": "ప్రస్తుత మీటర్ రీడింగ్",
    },
    "label.mf": {
        "en": "Multiplying factor",
        "te": "మల్టిప్లయింగ్ ఫ్యాక్టర్",
    },
    "label.kwh": {
        "en": "kWh consumed (optional)",
        "te": "kWh వినియోగం (ఐచ్ఛికం)",
    },
    "label.kvah": {
        "en": "kVAh consumed (optional)",
        "te": "kVAh వినియోగం (ఐచ్ఛికం)",
    },
    "label.tod_peak": {
        "en": "Time-of-day units: peak (optional, as printed)",
        "te": "టైమ్-ఆఫ్-డే యూనిట్లు: పీక్ (ఐచ్ఛికం, ముద్రించినట్టే)",
    },
    "label.tod_offpeak": {
        "en": "Time-of-day units: off-peak (optional, as printed)",
        "te": "టైమ్-ఆఫ్-డే యూనిట్లు: ఆఫ్-పీక్ (ఐచ్ఛికం, ముద్రించినట్టే)",
    },
    "label.tod_normal": {
        "en": "Time-of-day units: normal hours (optional, as printed)",
        "te": "టైమ్-ఆఫ్-డే యూనిట్లు: సాధారణ గంటలు (ఐచ్ఛికం, ముద్రించినట్టే)",
    },
    "label.fixed_chg": {
        "en": "Fixed / demand charge (Rs)",
        "te": "స్థిర ఛార్జీ / డిమాండ్ ఛార్జీ (రూ.)",
    },
    "label.energy_chg": {
        "en": "Energy charge (Rs)",
        "te": "యూనిట్ ఛార్జీ (రూ.)",
    },
    "label.duty": {
        "en": "Electricity duty (Rs)",
        "te": "విద్యుత్ డ్యూటీ (రూ.)",
    },
    "label.other_levies": {
        "en": "Other levies: FPPCA, true-up etc. (Rs)",
        "te": "ఇతర పన్నులు: FPPCA, ట్రూ-అప్ మొదలైనవి (రూ.)",
    },
    "label.arrears": {
        "en": "Arrears (Rs)",
        "te": "బకాయిలు (రూ.)",
    },
    "label.late_fee": {
        "en": "Late fee (Rs)",
        "te": "ఆలస్య రుసుము (రూ.)",
    },
    "label.adjustments": {
        "en": "Adjustments (Rs)",
        "te": "సర్దుబాట్లు (రూ.)",
    },
    "label.total": {
        "en": "Bill total (Rs)",
        "te": "బిల్లు మొత్తం (రూ.)",
    },
    "label.quintals": {
        "en": "Paddy milled in this bill period (quintals)",
        "te": "ఈ బిల్ కాలంలో మిల్లింగ్ చేసిన ధాన్యం (క్వింటాళ్లు)",
    },
    "label.synthetic": {
        "en": "Made-up demo data (True/False)",
        "te": "నమూనా (కృత్రిమ) డేటా (True/False)",
    },
    # --- Per-quintal figure names ---
    "tonnage_what.fixed": {
        "en": "Fixed electricity cost per quintal",
        "te": "క్వింటాల్‌కు స్థిర విద్యుత్ ఖర్చు",
    },
    "tonnage_what.variable": {
        "en": "Variable electricity cost per quintal",
        "te": "క్వింటాల్‌కు మారే విద్యుత్ ఖర్చు",
    },
}

GLOSSARY = [
    # Tariff terms that cannot be avoided, in plain words. No digits.
    {"term": {"en": "Contracted load (or contracted demand)", "te": "కాంట్రాక్ట్ లోడ్ (లేదా కాంట్రాక్ట్ డిమాండ్)"},
     "meaning": {"en": "The load (kW) or demand (kVA) written in your agreement with the DISCOM.",
                 "te": "డిస్కమ్‌తో మీ ఒప్పందంలో రాసిన లోడ్ (kW) లేదా డిమాండ్ (kVA)."}},
    {"term": {"en": "Recorded demand", "te": "రికార్డ్ అయిన డిమాండ్"},
     "meaning": {"en": "The highest load the meter recorded in the bill period.",
                 "te": "బిల్ కాలంలో మీటర్ నమోదు చేసిన అత్యధిక లోడ్."}},
    {"term": {"en": "Billing demand", "te": "బిల్లింగ్ డిమాండ్"},
     "meaning": {"en": "The demand the fixed charge is worked out on: the recorded demand, or a set share of the contracted load if that is higher.",
                 "te": "స్థిర ఛార్జీ లెక్కించే డిమాండ్: రికార్డ్ అయిన డిమాండ్, లేదా కాంట్రాక్ట్ లోడ్‌లో నిర్ణీత వాటా, ఏది ఎక్కువైతే అది."}},
    {"term": {"en": "Off-season", "te": "ఆఫ్-సీజన్"},
     "meaning": {"en": "Months outside the working season that the mill has declared to the DISCOM. In these months the fixed charge can be on a lower demand, and the rate per unit is higher.",
                 "te": "మిల్లు డిస్కమ్‌కు డిక్లేర్ చేసిన పని సీజన్ బయటి నెలలు. ఈ నెలల్లో స్థిర ఛార్జీ తక్కువ డిమాండ్‌పై పడవచ్చు; యూనిట్ రేటు ఎక్కువగా ఉంటుంది."}},
    {"term": {"en": "Fixed charge (demand charge)", "te": "స్థిర ఛార్జీ (డిమాండ్ ఛార్జీ)"},
     "meaning": {"en": "The part of the bill charged on demand, whether or not the mill runs.",
                 "te": "మిల్లు నడిచినా నడవకపోయినా డిమాండ్‌పై పడే బిల్లు భాగం."}},
    {"term": {"en": "Multiplying factor (MF)", "te": "మల్టిప్లయింగ్ ఫ్యాక్టర్ (MF)"},
     "meaning": {"en": "The number printed on the bill that the difference in meter readings is multiplied by to get units.",
                 "te": "యూనిట్లు రావడానికి మీటర్ రీడింగ్ తేడాను గుణించే, బిల్లులో ముద్రించిన సంఖ్య."}},
    {"term": {"en": "Standby month", "te": "స్టాండ్‌బై నెల"},
     "meaning": {"en": "A month in which recorded demand stayed at or below the off-season level, which is a share of the contracted load.",
                 "te": "రికార్డ్ అయిన డిమాండ్ ఆఫ్-సీజన్ స్థాయి (కాంట్రాక్ట్ లోడ్‌లో ఒక వాటా) వద్ద లేదా అంతకంటే తక్కువగా ఉన్న నెల."}},
    {"term": {"en": "Break-even units", "te": "బ్రేక్-ఈవెన్ యూనిట్లు"},
     "meaning": {"en": "The units at which a month costs the same under normal and off-season billing. Above it, off-season billing comes out higher.",
                 "te": "సాధారణ, ఆఫ్-సీజన్ బిల్లింగ్‌లలో ఒక నెల ఖర్చు సమానమయ్యే యూనిట్లు. అంతకు మించితే ఆఫ్-సీజన్ బిల్లింగ్ ఎక్కువ అవుతుంది."}},
    {"term": {"en": "Short run", "te": "కొద్దిసేపు రన్"},
     "meaning": {"en": "Our own indicator, not a tariff term: a month with high recorded demand but very few units.",
                 "te": "ఇది మా సొంత సూచిక, టారిఫ్ పదం కాదు: రికార్డ్ అయిన డిమాండ్ ఎక్కువగా ఉండి, యూనిట్లు చాలా తక్కువగా ఉన్న నెల."}},
]


def s(key: str, lang: str, **values) -> str:
    """One sentence, filled with computed values."""
    return SENTENCES[key][lang].format(**values)


def w(key: str, lang: str) -> str:
    return WORDS[key][lang]


def t(key: str, lang: str, **values) -> str:
    """Any entry by key: a sentence (filled with values) or a word."""
    if key in SENTENCES:
        return SENTENCES[key][lang].format(**values)
    return WORDS[key][lang]


def table(prefix: str) -> dict:
    """{lang: {name: template}} for the sentences 'prefix.name'."""
    return {lang: {k[len(prefix) + 1:]: v[lang] for k, v in SENTENCES.items()
                   if k.startswith(prefix + ".") and "." not in k[len(prefix) + 1:]}
            for lang in LANGS}


def words(prefix: str) -> dict:
    """{lang: {name: word}} for the words 'prefix.name'."""
    return {lang: {k[len(prefix) + 1:]: v[lang] for k, v in WORDS.items()
                   if k.startswith(prefix + ".")} for lang in LANGS}


def numbered(prefix: str) -> dict:
    """{lang: [sentence 1, sentence 2, ...]} for the sentences 'prefix.1', 'prefix.2', ..."""
    keys = sorted((k for k in SENTENCES if k.startswith(prefix + ".")),
                  key=lambda k: int(k.rsplit(".", 1)[1]))
    return {lang: [SENTENCES[k][lang] for k in keys] for lang in LANGS}
