let
    Source = Csv.Document(
        Web.Contents("https://raw.githubusercontent.com/farzanehsadeqi/euro-area-macro-monitor/main/data/bi/dim_indicator.csv"),
        [Delimiter = ",", Encoding = 65001, QuoteStyle = QuoteStyle.Csv]
    ),
    Headers = Table.PromoteHeaders(Source, [PromoteAllScalars = true]),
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
    })
in
    Typed
