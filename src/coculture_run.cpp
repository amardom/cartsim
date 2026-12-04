#include "cartffront/coculture_run.hpp"
#include <charconv>
#include <algorithm>
#include <sstream>
#include <set>
#include <cmath>
#include <filesystem>
#include <fstream>
#include <iomanip>
#include <locale>
#include <stdexcept>

namespace cartffront {
namespace {
template <class T> T number(std::string_view text) {
    T value{};
    auto [end, ec] = std::from_chars(text.data(), text.data() + text.size(), value);
    if (ec != std::errc{} || end != text.data() + text.size() || text.empty())
        throw std::invalid_argument("Invalid numeric argument");
    return value;
}
void validate(const CocultureRun& c) {
    if (c.max_targets == 0 || c.max_effectors == 0)
        throw std::invalid_argument("Invalid target resource cap");
    if (c.output.empty() || c.null_count > c.targets || !std::isfinite(c.recognition) ||
        c.recognition < 0 || c.recognition > 1)
        throw std::invalid_argument("Invalid output or recognition population");
    if (!std::isfinite(c.duration_min) || c.duration_min < 0 || !std::isfinite(c.sample_min) ||
        c.sample_min <= 0 || c.duration_min / c.sample_min > 1000000)
        throw std::invalid_argument("Invalid observation schedule (maximum one million intervals)");
    if (c.challenge_at_min) {
        if (!std::isfinite(*c.challenge_at_min) || *c.challenge_at_min <= 0 ||
            *c.challenge_at_min >= c.duration_min || c.challenge_targets == 0 ||
            c.challenge_targets > c.max_targets || !std::isfinite(c.challenge_recognition) ||
            c.challenge_recognition < 0 || c.challenge_recognition > 1)
            throw std::invalid_argument(
                "Invalid target challenge; require 0 < time < duration, positive count and q in [0,1]");
    } else if (c.challenge_targets != 0 || c.challenge_recognition != 1)
        throw std::invalid_argument("Challenge settings need --challenge-at");
    Coculture check(c.rates, 0, {c.recognition}, c.seed);
}
std::ofstream file(const std::filesystem::path& p) {
    std::ofstream f;
    f.exceptions(std::ios::failbit | std::ios::badbit);
    f.open(p);
    f.imbue(std::locale::classic());
    f << std::setprecision(17);
    return f;
}
const char* event_name(PairEventType type) {
    return type == PairEventType::encounter ? "encounter"
           : type == PairEventType::killing ? "killing"
                                            : "separation";
}
}
std::vector<CocultureInputTarget> read_coculture_targets(const std::string& path) {
    std::ifstream input(path);
    if (!input)
        throw std::invalid_argument("Cannot open target table");
    std::string line;
    auto next = [&]() {
        if (!std::getline(input, line))
            return false;
        if (!line.empty() && line.back() == '\r')
            line.pop_back();
        return true;
    };
    if (!next() || line != "target_id,source_id,recognition,cd19_value,cd19_unit")
        throw std::invalid_argument("Invalid target-table header");
    std::vector<CocultureInputTarget> rows;
    std::set<std::string> source_ids;
    const auto token = [](const std::string& value) {
        return !value.empty() &&
               value.find_first_not_of(
                   "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789_.:-") ==
                   std::string::npos;
    };
    while (next()) {
        std::vector<std::string> fields;
        std::size_t start = 0;
        for (std::size_t i = 0; i <= line.size(); ++i)
            if (i == line.size() || line[i] == ',') {
                fields.push_back(line.substr(start, i - start));
                start = i + 1;
            }
        if (fields.size() != 5)
            throw std::invalid_argument("Expected five target fields");
        const double q = number<double>(fields[2]);
        if (!std::isfinite(q) || q < 0 || q > 1 || !token(fields[1]) ||
            !source_ids.insert(fields[1]).second)
            throw std::invalid_argument("Invalid recognition or source identity");
        if (fields[3].empty() != fields[4].empty())
            throw std::invalid_argument("Measurement and unit must both be present or absent");
        if (!fields[3].empty()) {
            const double value = number<double>(fields[3]);
            if (!std::isfinite(value) || value < 0 || !token(fields[4]))
                throw std::invalid_argument("Invalid CD19 measurement");
        }
        rows.push_back({number<std::size_t>(fields[0]), fields[1], q, fields[3], fields[4]});
    }
    if (input.bad())
        throw std::runtime_error("Target table read failure");
    std::sort(rows.begin(), rows.end(), [](const auto& a, const auto& b) { return a.id < b.id; });
    for (std::size_t i = 0; i < rows.size(); ++i)
        if (rows[i].id != i)
            throw std::invalid_argument("Target IDs must be unique and cover 0 through N-1");
    return rows;
}
CocultureRun parse_coculture_run(const std::vector<std::string_view>& args) {
    if (args.empty())
        throw std::invalid_argument(
            "Usage: coculture_demo OUTPUT [--target-table FILE | --targets N --null-count N --recognition Q; --seed N --targets N --effectors N --null-count N --recognition Q --beta B --volume V --kill K --detach D --duration T --sample S]");
    CocultureRun c;
    c.output = args[0];
    std::vector<std::string_view> seen;
    for (std::size_t i = 1; i < args.size(); i += 2) {
        const auto key = args[i];
        if (i + 1 == args.size())
            throw std::invalid_argument("Missing option value");
        for (auto previous : seen)
            if (previous == key)
                throw std::invalid_argument("Duplicate option");
        seen.push_back(key);
        const auto v = args[i + 1];
        if (key == "--target-table") {
            if (v.empty())
                throw std::invalid_argument("Empty target-table path");
            c.target_table = v;
        } else if (key == "--seed")
            c.seed = number<std::uint64_t>(v);
        else if (key == "--targets")
            c.targets = number<std::size_t>(v);
        else if (key == "--effectors")
            c.effectors = number<std::size_t>(v);
        else if (key == "--null-count")
            c.null_count = number<std::size_t>(v);
        else if (key == "--recognition")
            c.recognition = number<double>(v);
        else if (key == "--beta")
            c.rates.beta_volume_per_min = number<double>(v);
        else if (key == "--volume")
            c.rates.volume = number<double>(v);
        else if (key == "--kill")
            c.rates.kill_per_contact_min = number<double>(v);
        else if (key == "--detach")
            c.rates.detach_per_contact_min = number<double>(v);
        else if (key == "--division")
            c.rates.division_per_min = number<double>(v);
        else if (key == "--challenge-at")
            c.challenge_at_min = number<double>(v);
        else if (key == "--challenge-targets")
            c.challenge_targets = number<std::size_t>(v);
        else if (key == "--challenge-recognition")
            c.challenge_recognition = number<double>(v);
        else if (key == "--effector-division")
            c.rates.effector_division_per_min = number<double>(v);
        else if (key == "--max-effectors")
            c.max_effectors = number<std::size_t>(v);
        else if (key == "--loss")
            c.rates.effector_loss_per_min = number<double>(v);
        else if (key == "--max-targets")
            c.max_targets = number<std::size_t>(v);
        else if (key == "--duration")
            c.duration_min = number<double>(v);
        else if (key == "--sample")
            c.sample_min = number<double>(v);
        else
            throw std::invalid_argument("Unknown option: " + std::string(key));
    }
    if (!c.target_table.empty())
        for (auto key : seen)
            if (key == "--targets" || key == "--null-count" || key == "--recognition")
                throw std::invalid_argument(
                    "Target table conflicts with generated population options");
    validate(c);
    return c;
}
void run_coculture(const CocultureRun& c) {
    validate(c);
    std::vector<CocultureInputTarget> input;
    if (!c.target_table.empty())
        input = read_coculture_targets(c.target_table);
    else
        for (std::size_t t = 0; t < c.targets; ++t)
            input.push_back({t, "synthetic_" + std::to_string(t),
                             t < c.null_count ? 0 : c.recognition, "", ""});
    const auto n = input.size();
    std::vector<double> q;
    for (const auto& t : input)
        q.push_back(t.recognition);
    Coculture model(c.rates, c.effectors, q, c.seed, c.max_targets, c.max_effectors);
    const bool expansion = c.rates.effector_division_per_min > 0;
    const bool challenge = c.challenge_at_min.has_value();
    const bool loss = c.rates.effector_loss_per_min > 0;
    const bool track_effectors = loss || expansion || challenge;
    const bool growth = c.rates.division_per_min > 0 || loss || expansion || challenge;
    const std::filesystem::path out(c.output);
    if (!std::filesystem::create_directory(out))
        throw std::runtime_error("Output directory already exists");
    auto archive = file(out / "input_targets.csv");
    archive << "target_id,source_id,recognition,cd19_value,cd19_unit\n";
    for (const auto& t : input)
        archive << t.id << ',' << t.source_id << ',' << t.recognition << ',' << t.cd19_value << ','
                << t.cd19_unit << '\n';
    archive.close();
    auto counts = file(out / "counts.csv");
    counts
        << "time_min,alive,killed,alive_null,alive_recognizable,free_effectors,engaged_effectors,free_effector_min,engaged_effector_min";
    if (growth)
        counts << ",births";
    if (track_effectors)
        counts << ",alive_effectors,lost_effectors,lost_effector_min";
    if (expansion || challenge)
        counts << ",effector_births";
    if (challenge)
        counts << ",added_targets,alive_initial,alive_challenge";
    counts << '\n';
    bool challenge_done = false;
    std::size_t added = 0, challenge_cohort = 0, challenge_first = 0;
    const auto observe = [&](double time) {
        if (challenge && !challenge_done && time == *c.challenge_at_min) {
            model.advance_to(time);
            const std::vector<double> batch(c.challenge_targets, c.challenge_recognition);
            challenge_first = model.add_targets(batch);
            added = batch.size();
            challenge_cohort = model.targets()[challenge_first].cohort;
            challenge_done = true;
        }
        model.advance_to(time);
        std::size_t alive = 0, nulls = 0, engaged = 0;
        double free_time = 0, contact_time = 0, lost_time = 0;
        const auto lost =
            std::count(model.living_effectors().begin(), model.living_effectors().end(), false);
        for (auto t : model.targets())
            if (t.alive) {
                ++alive;
                if (t.recognition == 0)
                    ++nulls;
            }
        for (auto p : model.partners())
            if (p != no_partner)
                ++engaged;
        for (auto b : model.budgets()) {
            free_time += b.free_min;
            contact_time += b.engaged_min;
            lost_time += b.lost_min;
        }
        counts << time << ',' << alive << ',' << model.targets().size() - alive << ',' << nulls
               << ',' << alive - nulls << ',' << model.partners().size() - lost - engaged << ','
               << engaged << ',' << free_time << ',' << contact_time;
        if (growth)
            counts << ',' << model.targets().size() - n - added;
        if (track_effectors)
            counts << ',' << model.partners().size() - lost << ',' << lost << ',' << lost_time;
        if (expansion || challenge)
            counts << ',' << model.partners().size() - c.effectors;
        if (challenge) {
            std::size_t initial_alive = 0, new_alive = 0;
            for (const auto& t : model.targets())
                if (t.alive) {
                    if (t.cohort == 0)
                        ++initial_alive;
                    else
                        ++new_alive;
                }
            counts << ',' << added << ',' << initial_alive << ',' << new_alive;
        }
        counts << '\n';
    };
    std::vector<double> observation_times{0};
    for (std::size_t i = 1;; ++i) {
        const double time = i * c.sample_min;
        if (time >= c.duration_min)
            break;
        observation_times.push_back(time);
    }
    if (c.duration_min > 0)
        observation_times.push_back(c.duration_min);
    if (challenge)
        observation_times.push_back(*c.challenge_at_min);
    std::sort(observation_times.begin(), observation_times.end());
    observation_times.erase(std::unique(observation_times.begin(), observation_times.end()),
                            observation_times.end());
    for (double time : observation_times)
        observe(time);
    counts.close();
    auto targets = file(out / "targets.csv");
    targets << "target_id,initial_recognition,alive,effector_id";
    if (growth)
        targets << ",parent_id,founder_id,birth_min";
    if (challenge)
        targets << ",cohort_id";
    targets << '\n';
    for (std::size_t i = 0; i < model.targets().size(); ++i) {
        const auto t = model.targets()[i];
        targets << i << ',' << t.recognition << ',' << t.alive << ',';
        if (t.effector != no_partner)
            targets << t.effector;
        if (growth) {
            targets << ',';
            if (t.parent != no_partner)
                targets << t.parent;
            targets << ',' << t.founder << ',' << t.birth_min;
        }
        if (challenge)
            targets << ',' << t.cohort;
        targets << '\n';
    }
    targets.close();
    auto events = file(out / "events.csv");
    events << "time_min,event,effector_id,target_id";
    if (growth)
        events << ",child_id";
    events << '\n';
    for (auto e : model.events()) {
        events << e.time_min << ','
               << (e.type == PairEventType::target_addition     ? "target_addition"
                   : e.type == PairEventType::division          ? "division"
                   : e.type == PairEventType::effector_division ? "effector_division"
                   : e.type == PairEventType::effector_loss     ? "effector_loss"
                                                                : event_name(e.type))
               << ',';
        if (e.effector != no_partner)
            events << e.effector;
        events << ',';
        if (e.target != no_partner)
            events << e.target;
        if (growth) {
            events << ',';
            if (e.child != no_partner)
                events << e.child;
        }
        events << '\n';
    }
    events.close();
    auto budgets = file(out / "effectors.csv");
    budgets << "effector_id,target_id,free_min,engaged_min";
    if (track_effectors)
        budgets << ",alive,lost_min";
    if (expansion || challenge)
        budgets << ",parent_id,founder_id,birth_min";
    budgets << '\n';
    for (std::size_t e = 0; e < model.partners().size(); ++e) {
        budgets << e << ',';
        if (model.partners()[e] != no_partner)
            budgets << model.partners()[e];
        budgets << ',' << model.budgets()[e].free_min << ',' << model.budgets()[e].engaged_min;
        if (track_effectors)
            budgets << ',' << model.living_effectors()[e] << ',' << model.budgets()[e].lost_min;
        if (expansion || challenge) {
            const auto lineage = model.effector_lineages()[e];
            budgets << ',';
            if (lineage.parent != no_partner)
                budgets << lineage.parent;
            budgets << ',' << lineage.founder << ',' << lineage.birth_min;
        }
        budgets << '\n';
    }
    budgets.close();
    if (challenge) {
        auto protocol = file(out / "interventions.csv");
        protocol << "time_min,event,count,recognition,cohort_id\n"
                 << *c.challenge_at_min << ",target_challenge," << added << ','
                 << c.challenge_recognition << ',' << challenge_cohort << '\n';
        protocol.close();
        auto added_table = file(out / "challenge_targets.csv");
        added_table << "target_id,cohort_id,recognition,source_id\n";
        for (std::size_t i = 0; i < added; ++i) {
            added_table << challenge_first + i << ',' << challenge_cohort << ','
                        << c.challenge_recognition << ",challenge_" << i << '\n';
        }
        added_table.close();
    }
    auto meta = file(out / "run.txt");
    meta << "schema="
         << (challenge   ? "coculture_v6"
             : expansion ? "coculture_v5"
             : loss      ? "coculture_v4"
             : growth    ? "coculture_v3"
                         : "coculture_v2")
         << "\nmodel="
         << (challenge   ? "well_mixed_external_target_challenge"
             : expansion ? "well_mixed_target_effector_birth_loss_population"
             : loss      ? "well_mixed_birth_loss_population"
             : growth    ? "well_mixed_birth_population"
                         : "well_mixed_fixed_population")
         << "\ncalibrated=false\nrecognition_model=effective_contact_hazard_multiplier\n"
         << "volume_unit=um3\ntime_unit=min\nseed=" << c.seed << "\ntargets=" << n
         << "\neffectors=" << c.effectors << "\nnull_count="
         << (c.target_table.empty() ? c.null_count : std::count(q.begin(), q.end(), 0.))
         << "\nrecognition=" << c.recognition
         << "\nbeta_um3_per_min=" << c.rates.beta_volume_per_min
         << "\nvolume_um3=" << c.rates.volume
         << "\nkill_per_contact_min=" << c.rates.kill_per_contact_min
         << "\ndetach_per_contact_min=" << c.rates.detach_per_contact_min
         << "\nduration_min=" << c.duration_min << "\nsample_min=" << c.sample_min
         << "\nassignment="
         << (c.target_table.empty() ? "first_null_count_ids_then_uniform" : "per_target_table")
         << "\ncd19_measurements=metadata_only_no_conversion\n";
    if (growth)
        meta << "division_per_min=" << c.rates.division_per_min << "\nmax_targets=" << c.max_targets
             << "\ninheritance=parent_retained_daughter_free_recognition_copied\n";
    if (track_effectors)
        meta << "effector_loss_per_min=" << c.rates.effector_loss_per_min
             << "\nloss_rule=irreversible_target_released_without_death\n";
    if (expansion || challenge)
        meta
            << "effector_division_per_min=" << c.rates.effector_division_per_min
            << "\nmax_effectors=" << c.max_effectors
            << "\neffector_division_rule=living_parent_retained_daughter_free\neffector_expansion=constant_per_living_effector_not_stimulation_dependent\n";
    if (challenge)
        meta
            << "challenge_at_min=" << *c.challenge_at_min << "\nchallenge_targets=" << added
            << "\nchallenge_recognition=" << c.challenge_recognition
            << "\nchallenge_rule=add_targets_retain_effectors_fixed_volume\nintervention_order=endogenous_then_addition_then_snapshot\n";
    meta << "status=complete\n";
    meta.close();
}
}
