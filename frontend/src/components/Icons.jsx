/** Small inline icons (decorative: always aria-hidden). */
const base = { viewBox: "0 0 24 24", "aria-hidden": "true", focusable: "false" };

export const PlayIcon = (props) => (
  <svg {...base} {...props}>
    <path d="M8 5.2v13.6a1 1 0 0 0 1.5.86l11-6.8a1 1 0 0 0 0-1.72l-11-6.8A1 1 0 0 0 8 5.2z" />
  </svg>
);

export const InfoIcon = (props) => (
  <svg {...base} {...props}>
    <path d="M12 2a10 10 0 1 0 0 20 10 10 0 0 0 0-20zm1 15h-2v-6h2v6zm0-8h-2V7h2v2z" />
  </svg>
);

export const CheckIcon = (props) => (
  <svg {...base} {...props}>
    <path d="M9.2 16.6 4.9 12.3l-1.4 1.4 5.7 5.7L20.5 8.1l-1.4-1.4z" />
  </svg>
);

export const HomeIcon = (props) => (
  <svg {...base} {...props}>
    <path d="M12 3 2 12h3v8h5v-6h4v6h5v-8h3z" />
  </svg>
);

export const LibraryIcon = (props) => (
  <svg {...base} {...props}>
    <path d="M4 6H2v14a2 2 0 0 0 2 2h14v-2H4V6zm16-4H8a2 2 0 0 0-2 2v12a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V4a2 2 0 0 0-2-2zm-8 12.5v-9l6 4.5-6 4.5z" />
  </svg>
);

export const CompassIcon = (props) => (
  <svg {...base} {...props}>
    <path d="M12 2a10 10 0 1 0 0 20 10 10 0 0 0 0-20zm3.8 6.2-2 5.6-5.6 2 2-5.6 5.6-2zM12 11a1 1 0 1 0 0 2 1 1 0 0 0 0-2z" />
  </svg>
);

export const SearchIcon = (props) => (
  <svg {...base} {...props}>
    <path d="M15.5 14h-.8l-.3-.3A6.5 6.5 0 1 0 14 15.5l.3.3v.8l5 5 1.5-1.5-5-5zm-6 0a4.5 4.5 0 1 1 0-9 4.5 4.5 0 0 1 0 9z" />
  </svg>
);

export const LogoutIcon = (props) => (
  <svg {...base} {...props}>
    <path d="M10 4H4v16h6v-2H6V6h4V4zm5.6 3.6L14.2 9l2 2H8v2h8.2l-2 2 1.4 1.4L20 12l-4.4-4.4z" />
  </svg>
);
