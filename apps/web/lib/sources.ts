export type SourceDomain = {
    id: string;
    label: string;
    description: string;
    primary: string;
    secondary: string;
    /** Tailwind Text Color For Accents On Landing Cards */
    accent: string;
    /** Tailwind Bg With Opacity For Card Glow */
    glow: string;
};

export const CORE_SOURCE_DOMAINS: SourceDomain[] = [
    {
        id: "marketplace",
        label: "Marketplace",
        description: "Compare Options And Open Product Links",
        primary: "Amazon",
        secondary: "eBay",
        accent: "text-amber-400",
        glow: "bg-amber-500/10",
    },
    {
        id: "electronics",
        label: "Electronics",
        description: "Laptops, Phones, Components",
        primary: "Best Buy",
        secondary: "Newegg",
        accent: "text-sky-400",
        glow: "bg-sky-500/10",
    },
    {
        id: "fashion",
        label: "Fashion",
        description: "Apparel And Style Search",
        primary: "Nike",
        secondary: "ASOS",
        accent: "text-rose-400",
        glow: "bg-rose-500/10",
    },
    {
        id: "news",
        label: "News",
        description: "Headlines And Article Links",
        primary: "BBC News",
        secondary: "Reuters",
        accent: "text-orange-400",
        glow: "bg-orange-500/10",
    },
    {
        id: "knowledge",
        label: "Knowledge",
        description: "Reference Summaries And Links",
        primary: "Wikipedia",
        secondary: "Britannica",
        accent: "text-violet-400",
        glow: "bg-violet-500/10",
    },
];

export const EXTENDED_SOURCE_HINT =
    "Travel, Entertainment, And Expert Review Sites Are Also On The Allowlist.";
