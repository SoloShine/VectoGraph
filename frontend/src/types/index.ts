export interface CollectionInfo {
  name: string
  count: number
}

export interface FieldInfo {
  type: string
  unique_count: number
  sample_values: string[]
}

export interface SchemaProfile {
  fields: Record<string, FieldInfo>
  suggested_group_field: string | null
  suggested_category_field: string | null
}

export interface SystemStats {
  total_documents: number
  total_groups: number
  total_categories: number
  groups: GroupInfo[]
}

export interface GroupInfo {
  name: string
  category_count: number
  document_count: number
}

export interface CategoryInfo {
  name: string
  document_count: number
}

export interface DocumentItem {
  id: string
  content: string
  metadata: Record<string, string | number | null>
}

export interface DocumentPage {
  items: DocumentItem[]
  total: number
  page: number
  size: number
  total_pages: number
}

export interface SearchResult {
  text: string
  metadata: Record<string, string | number | null>
  similarity: number
  distance: number
}

export interface SearchResponse {
  query: string
  results: SearchResult[]
}

export interface GraphEntity {
  id: string
  name: string
  type: string
  properties: string
}

export interface GraphTriple {
  subject: string
  predicate: string
  object: string
  valid_from: string | null
  valid_to: string | null
  confidence: number
}

export interface GraphData {
  entities: GraphEntity[]
  triples: GraphTriple[]
}
