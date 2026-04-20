export interface PalaceStats {
  total_drawers: number
  total_wings: number
  total_rooms: number
  wings: WingInfo[]
}

export interface WingInfo {
  name: string
  room_count: number
  drawer_count: number
}

export interface RoomInfo {
  name: string
  drawer_count: number
}

export interface DrawerItem {
  id: string
  content: string
  wing: string
  room: string
  source_file: string
  filed_at: string
  added_by: string
  chunk_index: number | null
}

export interface DrawerPage {
  items: DrawerItem[]
  total: number
  page: number
  size: number
  total_pages: number
}

export interface SearchResult {
  text: string
  wing: string
  room: string
  source_file: string
  similarity: number
  distance: number
  matched_via: string
  bm25_score?: number
}

export interface SearchResponse {
  query: string
  filters: { wing: string | null; room: string | null }
  total_before_filter: number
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
