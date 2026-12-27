let
    Source = Csv.Document(
        Web.Contents("https://raw.githubusercontent.com/farzanehsadeqi/euro-area-macro-monitor/main/data/bi/dim_date.csv"),
        [Delimiter = ",", Encoding = 65001, QuoteStyle = QuoteStyle.Csv]
    ),
    Headers = Table.PromoteHeaders(Source, [PromoteAllScalars = true]),
    // The "en-US" is not decoration. The CSV writes numbers with a dot and
    // dates as ISO. Without a culture, Power Query parses them with whatever
    // locale Windows happens to use, and on a German machine the dot reads as
    // a thousands separator: a policy rate of 3.88 becomes 388, and a value
    // carrying full float precision becomes a seventeen-digit integer. The
    // cards still render, which is what makes it dangerous.
    Typed = Table.TransformColumnTypes(Headers, {
        {"date_key",      type date},
        {"year",          Int64.Type},
        {"quarter",       Int64.Type},
        {"month",         Int64.Type},
        {"month_name",    type text},
        {"year_month",    type text},
        {"month_start",   type date},
        {"quarter_start", type date},
        {"day_of_week",   Int64.Type},
        {"is_weekday",    type logical}
    }, "en-US")
in
    Typed
