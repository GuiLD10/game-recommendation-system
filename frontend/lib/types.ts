export type GameCard = {
  id: number;
  name: string;
  year: number | null;
  image_url: string;
  genres: string[];
};

export type Review = { rating: number; text: string };

export type GameDetails = GameCard & {
  description: string;
  tags: string[];
  average: number | null;
  count: number;
  reviews: (Review & { username: string })[];
};

export type GamePage = { total: number; page_size: number; items: GameCard[] };

export type Profile = {
  username: string;
  reviews: (Review & { game: GameCard })[];
};

export type Recommendations = {
  total_ratings: number;
  items: (GameCard & { because: string | null })[];
};
