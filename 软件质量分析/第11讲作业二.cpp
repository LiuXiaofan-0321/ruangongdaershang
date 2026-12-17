#include <array>
#include <cmath>
#include <cstdlib>
#include <exception>
#include <iomanip>
#include <iostream>
#include <iterator>
#include <numeric>
#include <string>
using namespace std;

using Counts = array<int, 4>;  // High, Medium, Low, No
using Values = array<double, 4>;

struct Result {
    double H, T;
    Values d;
    string level;
};

string grade(double T, double dh, double dm, double dl) {
    if (T >= 9)
        return dh == 0 && dm == 0 && dl <= 0.4 ? "V" : "IV";
    if (T >= 7)
        return dh == 0 && dm <= 0.4 && dl <= 0.7 ? "IV" : "III";
    if (T >= 4)
        return dh <= 0.4 && dm <= 0.7 ? "III" : "II";
    if (T >= 2)
        return dh <= 0.7 ? "II" : "I";
    return "I";
}

Result evaluate(const Counts& n, const Values& alpha) {
    double H = 0;
    for (int i = 0; i < 4; ++i)
        H += alpha[i] * log10(n[i] + 1.0);

    double p = exp(-H);
    double T = p > 0.1 ? 10 * p : 1;
    double total = accumulate(n.begin(), n.end(), 0.0);
    Values d{};
    if (total > 0) {
        for (int i = 0; i < 4; ++i)
            d[i] = n[i] / total;
    }
    return {H, T, d, grade(T, d[0], d[1], d[2])};
}

const Values alpha = {0.9/2.1, 0.7/2.1, 0.4/2.1, 0.1/2.1};
const Values rounded = {0.43, 0.33, 0.19, 0.05};

struct Sample {
    string version;
    Counts n;
};

const Sample examples[] = {
    {"commons-io 2.0-2.1", {1, 0, 5, 46}},
    {"Xchart 3.5.4-3.6.1", {20, 0, 0, 107}},
    {"swagger-core 1.6.2-2.1.4", {273, 1, 0, 366}},
    {"swagger-core 1.6.6-2.1.13", {280, 1, 0, 383}},
    {"Java-Chassis 1.3.1-2.0.2", {243, 32, 3, 193}},
    {"Tomcat 9.0.81-9.0.82", {4, 4, 0, 0}},
    {"mybatis-plus 3.3.1-3.4.2", {0, 0, 0, 0}},
    {"commons-beanutils 1.6-1.8.0", {22, 3, 22, 482}},
    {"commons-codec 1.6-1.7", {8, 7, 1, 68}},
    {"commons-fileupload 1.2-1.2.2", {1, 0, 2, 30}},
    {"commons-fileupload 1.3-1.3.1", {0, 1, 0, 2}},
    {"nftables 0.9.4-1.0.0", {0, 0, 0, 2}},
    {"Tcl/Tk 8.6.10-8.6.12", {0, 0, 3, 12}},
    {"JsonCpp 1.7.7-1.8.0", {0, 0, 3, 1}},
    {"JsonCpp 1.7.7-1.9.4", {16, 9, 48, 29}},
};

void show(const Sample& s) {
    Result r = evaluate(s.n, alpha);
    cout << left << setw(29) << s.version << right << fixed
         << setprecision(6) << setw(9) << r.H
         << setprecision(5) << setw(9) << r.T;
    for (double x : r.d)
        cout << setprecision(3) << setw(6) << x;
    cout << setw(6) << r.level << '\n';
}

int main(int argc, char* argv[]) {
    int status = 0;
    cout << left << setw(29) << "Version pair" << right
         << setw(9) << "H" << setw(9) << "T"
         << "   d_h   d_m   d_l   d_o Level\n";
    cout << string(77, '-') << '\n';
    if (argc == 1) {
        int same = 0;
        for (const auto& s : examples) {
            show(s);
            if (evaluate(s.n, alpha).level == evaluate(s.n, rounded).level)
                ++same;
        }
        cout << "\nSame level with rounded weights: " << same
             << " / " << size(examples) << '\n';
    } else {
        Counts n{};
        bool valid = argc == 5;
        for (int i = 0; valid && i < 4; ++i) {
            string arg = argv[i + 1];
            try {
                size_t end;
                n[i] = stoi(arg, &end);
                valid = end == arg.size() && n[i] >= 0;
            } catch (const exception&) {
                valid = false;
            }
        }
        if (valid)
            show({"Custom", n});
        else {
            cout << "Enter four nonnegative integers: n_h n_m n_l n_o\n";
            status = 1;
        }
    }
    cout << flush;
    system("pause");
    return status;
}
