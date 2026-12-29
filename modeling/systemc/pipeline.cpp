// pipeline.cpp - SystemC model of the reader: from pressing CAPTURE to the end of the page.
//
// Button -> Capture -> Preprocess -> OCR -> TTS -> Audio
// Each stage is an SC_MODULE; stages are connected by sc_fifo channels.
// A stage "works" by waiting the time it needs (measured on the Pi 5):
//     wait(sc_time(t_ocr, SC_SEC));
// The model predicts:
//   * TTFA  = time from the button press to the first sound
//   * total = time until the last sentence has been played
//   * underruns = how often the speaker had to wait for the synthesizer (or for the rest of the page)
//   * spare = mode early: seconds of speech left when the whole page has been read
//
// Three ways of speaking, chosen with  mode = ...
//   early       read the top of the page (t_head), speak its n_head sentences; the whole page is
//               read (t_ocr) while they are spoken (since 29/12, Controller._read_early)
//   sequential  synthesize ALL sentences, then start playing
//   pipeline    play sentence 1 while the next ones are synthesized (code/player.py)
// Any parameter can be changed on the command line, after the file:
//   ./pipeline params_pi.txt mode=sequential
//   ./pipeline params_pi.txt t_ocr=6.0 lookahead=1
//   ./pipeline params_early.txt t_ocr=30        # when does the voice have to wait?
//
// Build and run:   make && ./pipeline params_pi.txt
#include <systemc>

#include <cstdlib>
#include <fstream>
#include <iomanip>
#include <iostream>
#include <map>
#include <sstream>
#include <string>
#include <vector>

using namespace sc_core;

// ------------------------------------------------------------ parameters
struct Params {
    double t_cap = 3.12;                // light on, 2 s wait, autofocus, photo (s)
    double t_pre = 0.39;                // preprocessing (s)
    double t_ocr = 3.43;                // OCR + layout (s)
    double t_head = 1.42;               // mode early: OCR of the top of the page (s)
    int n_head = 6;                     // mode early: sentences spoken from the top
    double tts_fixed = 0.0;             // TTS: time per sentence that does not depend on its length (s)
    double rtf = 0.11;                  // TTS: synthesis time / audio length
    double gap = 0.15;                  // pause after every sentence (s), tts.sentence_gap_s
    int lookahead = 2;                  // sentences prepared ahead of playback
    std::string mode = "pipeline";      // early | pipeline | sequential
    std::vector<double> sentence_s;     // audio length of every sentence (s)
    int n_sentences = 12;
    double sentence_avg = 3.0;
};

static std::string trim(const std::string& s) {
    const char* ws = " \t\r\n";
    size_t a = s.find_first_not_of(ws);
    if (a == std::string::npos) return "";
    size_t b = s.find_last_not_of(ws);
    return s.substr(a, b - a + 1);
}

static void apply(Params& p, const std::string& k, const std::string& v) {
    if (k == "t_cap") p.t_cap = std::atof(v.c_str());
    else if (k == "t_pre") p.t_pre = std::atof(v.c_str());
    else if (k == "t_ocr") p.t_ocr = std::atof(v.c_str());
    else if (k == "t_head") p.t_head = std::atof(v.c_str());
    else if (k == "n_head") p.n_head = std::atoi(v.c_str());
    else if (k == "tts_fixed") p.tts_fixed = std::atof(v.c_str());
    else if (k == "gap") p.gap = std::atof(v.c_str());
    else if (k == "rtf") p.rtf = std::atof(v.c_str());
    else if (k == "lookahead") p.lookahead = std::atoi(v.c_str());
    else if (k == "mode") p.mode = v;
    else if (k == "n_sentences") { p.n_sentences = std::atoi(v.c_str()); p.sentence_s.clear(); }
    else if (k == "sentence_s_avg") { p.sentence_avg = std::atof(v.c_str()); p.sentence_s.clear(); }
    else if (k == "sentence_s") {                     // list: 2.1, 3.4, 1.8 ...
        p.sentence_s.clear();
        std::stringstream ss(v);
        std::string item;
        while (std::getline(ss, item, ',')) p.sentence_s.push_back(std::atof(item.c_str()));
    } else {
        std::cerr << "unknown parameter: " << k << "\n";
    }
}

static void apply_line(Params& p, std::string line) {
    size_t hash = line.find('#');
    if (hash != std::string::npos) line = line.substr(0, hash);
    size_t eq = line.find('=');
    if (eq == std::string::npos) return;
    apply(p, trim(line.substr(0, eq)), trim(line.substr(eq + 1)));
}

static Params load_params(const std::string& file, int argc, char* argv[]) {
    Params p;
    std::ifstream f(file);
    if (!f) std::cerr << "cannot open " << file << ", using default values\n";
    std::string line;
    while (std::getline(f, line)) apply_line(p, line);
    for (int i = 2; i < argc; ++i) apply_line(p, argv[i]);     // command-line overrides
    if (p.sentence_s.empty()) p.sentence_s.assign(p.n_sentences, p.sentence_avg);
    return p;
}

// ------------------------------------------------------------ results
struct Results {
    double t_press = 0, t_first_audio = -1, t_end = 0;
    int underruns = 0;
    double wait_s = 0;                  // total silence while waiting for TTS
    int max_ready = 0;                  // most sentences waiting in the audio FIFO
    double spare = -1;                  // mode early: speech left when the page has been read (s)
};
static Results R;

// ------------------------------------------------------------ modules
SC_MODULE(Button) {
    sc_fifo_out<int> out;
    void run() {
        R.t_press = sc_time_stamp().to_seconds();
        out.write(1);                   // one press of CAPTURE at t = 0
    }
    SC_CTOR(Button) { SC_THREAD(run); }
};

// A stage that takes one item, works `delay` seconds, passes it on.
SC_MODULE(Stage) {
    sc_fifo_in<int> in;
    sc_fifo_out<int> out;
    double delay = 0.0;
    void run() {
        while (true) {
            int item = in.read();
            wait(sc_time(delay, SC_SEC));
            out.write(item);
        }
    }
    SC_CTOR(Stage) { SC_THREAD(run); }
};

// OCR: one page in, n sentences out (all at the same time, when OCR ends).
// early: first the sentences of the top of the page. The OCR of the whole page starts when the
//        voice starts (at most 1.5 s later), and gives the sentences after the top.
SC_MODULE(Ocr) {
    sc_fifo_in<int> in;
    sc_in<bool> speaking;
    sc_fifo_out<int> out;
    const Params* p = nullptr;
    void run() {
        int n = static_cast<int>(p->sentence_s.size()), first = 0;
        in.read();
        if (p->mode == "early") {
            first = p->n_head < n ? p->n_head : n;
            wait(sc_time(p->t_head, SC_SEC));
            for (int i = 0; i < first; ++i) out.write(i);
            wait(sc_time(1.5, SC_SEC), speaking.posedge_event());
        }
        wait(sc_time(p->t_ocr, SC_SEC));
        if (p->mode == "early") {
            double head = 0;
            for (int i = 0; i < first; ++i) head += p->sentence_s[i] + p->gap;
            double left = R.t_first_audio + head - sc_time_stamp().to_seconds();
            R.spare = R.t_first_audio < 0 ? head : (left > 0 ? left : 0);
        }
        for (int i = first; i < n; ++i) out.write(i);
    }
    SC_CTOR(Ocr) { SC_THREAD(run); }
};

// TTS (producer thread of the Player).
// pipeline  : one sentence at a time; the audio FIFO is small, when it is full
//             TTS waits = "lookahead" limit.
// sequential: synthesize every sentence first, then hand them all to Audio.
SC_MODULE(Tts) {
    sc_fifo_in<int> in;
    sc_fifo_out<int> out;
    const Params* p = nullptr;
    void run() {
        int n = static_cast<int>(p->sentence_s.size());
        if (p->mode == "sequential") {
            std::vector<int> done;
            for (int k = 0; k < n; ++k) {
                int i = in.read();
                wait(sc_time(p->tts_fixed + p->rtf * p->sentence_s[i], SC_SEC));
                done.push_back(i);
            }
            for (int i : done) out.write(i);
            return;
        }
        while (true) {
            int i = in.read();
            wait(sc_time(p->tts_fixed + p->rtf * p->sentence_s[i], SC_SEC));
            out.write(i);
        }
    }
    SC_CTOR(Tts) { SC_THREAD(run); }
};

// Audio (AudioOut thread + speaker): plays sentence after sentence.
SC_MODULE(Audio) {
    sc_fifo_in<int> in;
    sc_out<bool> speaking;              // true from the first sound on
    const Params* p = nullptr;
    void run() {
        int n = static_cast<int>(p->sentence_s.size());
        for (int k = 0; k < n; ++k) {
            double before = sc_time_stamp().to_seconds();
            bool empty = (in.num_available() == 0);
            int i = in.read();                         // waits if TTS is not ready
            double now = sc_time_stamp().to_seconds();
            if (k == 0) {
                R.t_first_audio = now;
                speaking.write(true);
            } else if (empty) {
                R.underruns++;
                R.wait_s += now - before;
            }
            if (in.num_available() > R.max_ready) R.max_ready = in.num_available();
            wait(sc_time(p->sentence_s[i] + p->gap, SC_SEC));   // playing
        }
        R.t_end = sc_time_stamp().to_seconds();
    }
    SC_CTOR(Audio) { SC_THREAD(run); }
};

// ------------------------------------------------------------ main
int sc_main(int argc, char* argv[]) {
    std::string file = argc > 1 ? argv[1] : "params_pi.txt";
    Params p = load_params(file, argc, argv);
    int n = static_cast<int>(p.sentence_s.size());
    double audio_total = 0;
    for (double s : p.sentence_s) audio_total += s;

    // FIFO size lookahead-1: + 1 sentence finished but waiting to be written
    // + 1 playing = lookahead + 1 sentences ready, like player.py
    int audio_fifo = p.lookahead > 1 ? p.lookahead - 1 : 1;
    if (p.mode == "sequential") audio_fifo = n > 0 ? n : 1;   // everything is kept

    sc_fifo<int> f_press("f_press", 1), f_photo("f_photo", 1), f_clean("f_clean", 1);
    sc_fifo<int> f_sent("f_sent", n > 0 ? n : 1), f_audio("f_audio", audio_fifo);

    sc_signal<bool> speaking("speaking");

    Button button("button");
    Stage capture("capture"), preprocess("preprocess");
    Ocr ocr("ocr");
    Tts tts("tts");
    Audio audio("audio");

    capture.delay = p.t_cap;
    preprocess.delay = p.t_pre;
    ocr.p = &p;
    tts.p = &p;
    audio.p = &p;

    button.out(f_press);
    capture.in(f_press);      capture.out(f_photo);
    preprocess.in(f_photo);   preprocess.out(f_clean);
    ocr.in(f_clean);          ocr.out(f_sent);
    tts.in(f_sent);           tts.out(f_audio);
    audio.in(f_audio);
    audio.speaking(speaking); ocr.speaking(speaking);

    sc_start();

    double ttfa = R.t_first_audio - R.t_press;
    std::cout << std::fixed << std::setprecision(3)
              << "params           : " << file << "\n"
              << "sentences        : " << n << " (" << audio_total << " s of audio)\n"
              << "stages (s)       : cap " << p.t_cap << ", pre " << p.t_pre
              << ", ocr " << p.t_ocr << ", rtf " << p.rtf << ", lookahead " << p.lookahead << "\n"
              << "mode             : " << p.mode << "\n"
              << "TTFA predicted   : " << ttfa << " s\n"
              << "page finished at : " << R.t_end << " s\n"
              << "underruns        : " << R.underruns << " (" << R.wait_s << " s of silence)\n"
              << "max ready in FIFO: " << R.max_ready << "\n";
    if (p.mode == "early")
        std::cout << "top of the page  : " << p.t_head << " s, " << p.n_head << " sentences\n"
                  << "speech left when the page is read: " << R.spare << " s\n";
    std::cout
              << "RESULT mode=" << p.mode << " ttfa=" << ttfa << " total=" << R.t_end
              << " underruns=" << R.underruns;
    if (p.mode == "early") std::cout << " spare=" << R.spare << " wait=" << R.wait_s;
    std::cout << "\n";
    return 0;
}
