/** Chess tips for beginners, grouped so they can be browsed (Tips page) or rotated (tip bar). */
export interface TipGroup {
  title: string;
  tips: { tip: string; why: string }[];
}

export const TIP_GROUPS: TipGroup[] = [
  {
    title: "Every move",
    tips: [
      { tip: "Before every move: checks, captures, threats — for both sides.", why: "Most games are lost to something one of these three would have shown." },
      { tip: "Ask: what did my opponent's last move attack?", why: "Every move creates a threat or removes a defender. Find it first." },
      { tip: "Is any of my pieces loose (attacked and not defended enough)?", why: "Loose pieces are the #1 reason club games are lost." },
      { tip: "When you see a good move, look for a better one.", why: "The first idea is rarely the best — a 10-second second look pays off." },
      { tip: "Before you move a piece, ask what it was defending.", why: "Moving a defender is the most common way to hang something." },
    ],
  },
  {
    title: "Opening",
    tips: [
      { tip: "Control the centre with pawns and pieces.", why: "Pieces in the centre reach more squares." },
      { tip: "Develop knights and bishops before moving a piece twice.", why: "Every tempo spent re-moving a piece is a tempo your opponent develops." },
      { tip: "Castle early — usually within the first 10 moves.", why: "A king in the centre is a target once lines open." },
      { tip: "Don't bring the queen out early.", why: "It gets chased with tempo while your opponent develops." },
      { tip: "Know why your opening moves are played, not just the moves.", why: "When the opponent leaves the book, ideas tell you what to do." },
    ],
  },
  {
    title: "Middlegame",
    tips: [
      { tip: "Ahead in development? Open the position.", why: "Open lines let your extra active pieces attack." },
      { tip: "Put rooks on open files.", why: "A rook on an open file can reach the 7th rank and the enemy king." },
      { tip: "A knight on the rim is dim.", why: "On the edge a knight controls half as many squares." },
      { tip: "Improve your worst piece when there's nothing to calculate.", why: "Small improvements add up to a winning position." },
      { tip: "Attack where you have more pieces.", why: "Attacks succeed when attackers outnumber defenders." },
    ],
  },
  {
    title: "Trades",
    tips: [
      { tip: "Ahead in material? Trade pieces, not pawns.", why: "Fewer pieces means less counterplay and an easier endgame." },
      { tip: "Behind? Keep the queens on and make the position messy.", why: "Complications give the defender practical chances." },
      { tip: "Trade your bad pieces for their good ones.", why: "Quality matters more than counting points." },
    ],
  },
  {
    title: "Endgame",
    tips: [
      { tip: "In the endgame the king is a fighting piece. Use it.", why: "With queens off, the king is safe and strong in the centre." },
      { tip: "Rooks belong behind passed pawns — yours or theirs.", why: "Behind the pawn, the rook's range grows as the pawn advances." },
      { tip: "Passed pawns must be pushed.", why: "Every step forward ties down more enemy pieces." },
      { tip: "Know the basic mates: king and queen, king and rook.", why: "Without them, won games end in stalemate or a draw." },
    ],
  },
  {
    title: "Saving games",
    tips: [
      { tip: "Lost position? Look for stalemate tricks, perpetual check and fortresses.", why: "Many lost games are drawn by a defender who keeps looking." },
      { tip: "Never resign in a position you haven't checked for tricks.", why: "Your opponent can still blunder — make them prove it." },
      { tip: "When defending, trade attackers.", why: "Each trade reduces the force aimed at your king." },
    ],
  },
  {
    title: "Practical",
    tips: [
      { tip: "Use your clock: think on critical moves, play fast on obvious ones.", why: "Time trouble causes more blunders than lack of knowledge." },
      { tip: "After every game, find your first mistake.", why: "That's the moment to study — Dron does this automatically." },
      { tip: "Train a little every day rather than a lot once a week.", why: "Spaced, regular practice is how patterns stick." },
    ],
  },
];

export const ALL_TIPS = TIP_GROUPS.flatMap((g) => g.tips.map((t) => ({ ...t, group: g.title })));
