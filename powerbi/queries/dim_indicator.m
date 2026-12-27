let
    Source = Csv.Document(
        Web.Contents("https://raw.githubusercontent.com/farzanehsadeqi/euro-area-macro-monitor/main/data/bi/dim_indicator.csv"),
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
        {"indicator_key",   type text},
        {"indicator_label", type text},
        {"description",     type text},
        {"region_key",      type text},
        {"category",        type text},
        {"unit",            type text},
        {"measure_type",    type text},
        {"geo_coverage",    type text},
        {"source_system",   type text},
        {"frequency",       type text},
        {"is_derived",      type logical}
    }, "en-US")
in
    Typed
