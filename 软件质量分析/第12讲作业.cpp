#include <algorithm>
#include <cmath>
#include <cstdlib>
#include <iomanip>
#include <iostream>
#include <string>
using namespace std;

struct Data {
    int high, medium, low, mandatory, recommended;
};

struct Weight {
    const char* name;
    double high, medium, low, alpha;
};

const Weight weights[] = {
    {"Fun", 0.664, 0.323, 0.013, 0.377},
    {"Rel", 0.357, 0.499, 0.144, 0.151},
    {"Sur", 0.434, 0.495, 0.071, 0.174},
    {"Mai", 0.061, 0.683, 0.256, 0.298}
};

string grade(double t, double dm, double dr) {
    if (t >= 9)   return dm == 0 && dr <= 0.10 ? "V" : "IV";
    if (t >= 7.5) return dm <= 0.05 && dr <= 0.20 ? "IV" : "III";
    if (t >= 5.5) return dm <= 0.15 && dr <= 0.30 ? "III" : "II";
    if (t >= 3)   return dm <= 0.25 && dr <= 0.40 ? "II" : "I";
    return "I";
}

void evaluate(const string& title, const Data (&input)[4]) {
    double tm = 1, mandatory = 0, recommended = 0;
    cout << title << "\nAttr       Risk      Rules          H          T\n";
    for (int i = 0; i < 4; ++i) {
        const auto& a = input[i];
        const auto& w = weights[i];
        double risk = w.high * log10(a.high + 1.0)
                    + w.medium * log10(a.medium + 1.0)
                    + w.low * log10(a.low + 1.0);
        double rules = 5 * log10(a.mandatory + 1.0)
                     + 0.35 * log10(a.recommended + 1.0);
        double h = risk + rules;
        double t = max(1.0, 10 * exp(-h));
        tm *= pow(t, w.alpha);
        mandatory += a.mandatory;
        recommended += a.recommended;
        cout << w.name << setw(12) << risk << setw(11) << rules
             << setw(11) << h << setw(11) << t << '\n';
    }
    double dm = mandatory / 87, dr = recommended / 28;
    cout << "d_mandatory = " << dm << "   d_recommended = " << dr
         << "\nTm = " << tm << "   Grade = " << grade(tm, dm, dr) << "\n\n";
}

int main() {
    cout << fixed << setprecision(6);
    const Data ex1[4] = {{0,4,0,1,0}, {}, {}, {}};
    const Data ex2[4] = {{0,1,0,1,0}, {}, {}, {0,3,0,1,0}};
    evaluate("Example 1", ex1);
    evaluate("Example 2 (ds_app.c)", ex2);

    double first = pow(6.583, 0.377) * pow(10.0, 0.623);
    double second = pow(7.79, 0.377) * pow(10.0, 0.325) * pow(7.85, 0.298);
    cout << "Using the attribute scores printed on the slides:\n"
         << "Example 1: " << first << "   " << grade(first, 1.0/87, 0) << '\n'
         << "Example 2: " << second << "   " << grade(second, 2.0/87, 0) << endl;
    system("pause");
    return 0;
}
