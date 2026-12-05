let
    Source = Csv.Document(Web.Contents("https://raw.githubusercontent.com", [RelativePath = "Durdenxito/investigaciones-tacna-data/main/data/analysis_features.csv"]), [Delimiter = ",", Encoding = 65001, QuoteStyle = QuoteStyle.Csv]),
    Headers = Table.PromoteHeaders(Source, [PromoteAllScalars = true]),
    Types = Table.TransformColumnTypes(Headers, {{"record_id", type text}, {"processing_status", type text}, {"application_status", type text}, {"review_status", type text}, {"faculty", type text}, {"school", type text}, {"analyzed_at", type text}})
in
    Types
