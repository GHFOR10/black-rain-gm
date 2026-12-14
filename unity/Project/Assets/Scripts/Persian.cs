using System.Collections.Generic;
using System.Text;

// Minimal Persian/Arabic reshaper + bidi for Unity legacy Text.
// Converts logical-order Persian to presentation forms in visual order.
public static class Persian
{
    struct Forms { public char Iso, Fin, Ini, Med; public bool Dual; }
    static readonly Dictionary<char, Forms> Map = new Dictionary<char, Forms>();
    static void Add(char c, int iso, int fin, int ini, int med, bool dual)
    { Map[c] = new Forms { Iso = (char)iso, Fin = (char)fin, Ini = (char)ini, Med = (char)med, Dual = dual }; }
    static void AddR(char c, int iso, int fin) { Add(c, iso, fin, iso, fin, false); }

    static Persian()
    {
        AddR('ء', 0xFE80, 0xFE80);
        AddR('آ', 0xFE81, 0xFE82); AddR('أ', 0xFE83, 0xFE84); AddR('ؤ', 0xFE85, 0xFE86);
        AddR('إ', 0xFE87, 0xFE88); Add('ئ', 0xFE89, 0xFE8A, 0xFE8B, 0xFE8C, true);
        AddR('ا', 0xFE8D, 0xFE8E);
        Add('ب', 0xFE8F, 0xFE90, 0xFE91, 0xFE92, true);
        AddR('ة', 0xFE93, 0xFE94);
        Add('ت', 0xFE95, 0xFE96, 0xFE97, 0xFE98, true);
        Add('ث', 0xFE99, 0xFE9A, 0xFE9B, 0xFE9C, true);
        Add('ج', 0xFE9D, 0xFE9E, 0xFE9F, 0xFEA0, true);
        Add('ح', 0xFEA1, 0xFEA2, 0xFEA3, 0xFEA4, true);
        Add('خ', 0xFEA5, 0xFEA6, 0xFEA7, 0xFEA8, true);
        AddR('د', 0xFEA9, 0xFEAA); AddR('ذ', 0xFEAB, 0xFEAC);
        AddR('ر', 0xFEAD, 0xFEAE); AddR('ز', 0xFEAF, 0xFEB0);
        Add('س', 0xFEB1, 0xFEB2, 0xFEB3, 0xFEB4, true);
        Add('ش', 0xFEB5, 0xFEB6, 0xFEB7, 0xFEB8, true);
        Add('ص', 0xFEB9, 0xFEBA, 0xFEBB, 0xFEBC, true);
        Add('ض', 0xFEBD, 0xFEBE, 0xFEBF, 0xFEC0, true);
        Add('ط', 0xFEC1, 0xFEC2, 0xFEC3, 0xFEC4, true);
        Add('ظ', 0xFEC5, 0xFEC6, 0xFEC7, 0xFEC8, true);
        Add('ع', 0xFEC9, 0xFECA, 0xFECB, 0xFECC, true);
        Add('غ', 0xFECD, 0xFECE, 0xFECF, 0xFED0, true);
        Add('ف', 0xFED1, 0xFED2, 0xFED3, 0xFED4, true);
        Add('ق', 0xFED5, 0xFED6, 0xFED7, 0xFED8, true);
        Add('ك', 0xFED9, 0xFEDA, 0xFEDB, 0xFEDC, true);
        Add('ل', 0xFEDD, 0xFEDE, 0xFEDF, 0xFEE0, true);
        Add('م', 0xFEE1, 0xFEE2, 0xFEE3, 0xFEE4, true);
        Add('ن', 0xFEE5, 0xFEE6, 0xFEE7, 0xFEE8, true);
        AddR('و', 0xFEE9, 0xFEEA);
        Add('ه', 0xFEEB, 0xFEEC, 0xFEED, 0xFEEE, true);
        AddR('ى', 0xFEEF, 0xFEF0);
        Add('ي', 0xFEF1, 0xFEF2, 0xFEF3, 0xFEF4, true);
        Add('پ', 0xFB56, 0xFB57, 0xFB58, 0xFB59, true);
        Add('چ', 0xFB7A, 0xFB7B, 0xFB7C, 0xFB7D, true);
        AddR('ژ', 0xFB8A, 0xFB8B);
        Add('ک', 0xFB8E, 0xFB8F, 0xFB90, 0xFB91, true);
        Add('گ', 0xFB92, 0xFB93, 0xFB94, 0xFB95, true);
        Add('ی', 0xFBFC, 0xFBFD, 0xFBFE, 0xFBFF, true);
    }

    static bool IsLetter(char c) { return Map.ContainsKey(c); }

    public static string Shape(string s)
    {
        if (string.IsNullOrEmpty(s)) return s;
        // convert digits to Persian digits first (keep as digit run)
        var src = new StringBuilder();
        foreach (char c in s)
            src.Append(c >= '0' && c <= '9' ? (char)('۰' + (c - '0')) : c);
        s = src.ToString();

        // lam-alef ligature (font lacks FEFD/FEFE, has FEFB/FEFC)
        var lig = new StringBuilder();
        for (int i = 0; i < s.Length; i++)
        {
            if (s[i] == 'ل' && i + 1 < s.Length && s[i + 1] == 'ا')
            {
                bool prevJoins = i > 0 && IsLetter(s[i - 1]) && Map[s[i - 1]].Dual;
                lig.Append(prevJoins ? (char)0xFEFC : (char)0xFEFB);
                i++;
            }
            else lig.Append(s[i]);
        }
        s = lig.ToString();

        int n = s.Length;
        var shaped = new char[n];
        for (int i = 0; i < n; i++)
        {
            char c = s[i];
            Forms f;
            if (!Map.TryGetValue(c, out f)) { shaped[i] = c; continue; }
            bool prevJoins = i > 0 && IsLetter(s[i - 1]) && Map[s[i - 1]].Dual;
            bool nextJoins = f.Dual && i < n - 1 && IsLetter(s[i + 1]);
            shaped[i] = prevJoins && nextJoins ? f.Med
                      : prevJoins ? f.Fin
                      : nextJoins ? f.Ini : f.Iso;
            // font fix: و isolated/final presentation glyphs are wrong (render as ه);
            // FEED maps to the true و glyph in this font
            if (c == 'و') shaped[i] = (char)0xFEED;
            if (c == 'ه' && !prevJoins && nextJoins) shaped[i] = (char)0xFEE9;
        }
        // reverse to visual order, preserving digit/latin runs
        var result = new StringBuilder();
        int idx = n - 1;
        while (idx >= 0)
        {
            char c = shaped[idx];
            if ((c >= '۰' && c <= '۹') || (c >= '0' && c <= '9') ||
                (c >= 'a' && c <= 'z') || (c >= 'A' && c <= 'Z'))
            {
                int start = idx;
                while (start >= 0 && ((shaped[start] >= '۰' && shaped[start] <= '۹') ||
                       (shaped[start] >= 'a' && shaped[start] <= 'z') ||
                       (shaped[start] >= 'A' && shaped[start] <= 'Z') ||
                       shaped[start] == '.' || shaped[start] == '/'))
                    start--;
                for (int k = start + 1; k <= idx; k++) result.Append(shaped[k]);
                idx = start;
            }
            else { result.Append(c); idx--; }
        }
        return result.ToString();
    }
}
