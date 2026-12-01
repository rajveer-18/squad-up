package squadup;

import java.util.ArrayList;
import java.util.List;

/**
 * Squad Up - Business Logic (Java version)
 *
 * The Squad Up website is built in Python (Flask). JUnit and JaCoCo work only
 * with Java, so, as allowed by the guidelines for non-Java projects, the main
 * business rules of the two tested modules are written here in Java.
 *
 * Module 1: Turf Booking and Slot Management
 * Module 2: Community Management
 */
public class SquadUpBusinessLogic {

    public static final int SLOTS_PER_TURF = 24;
    public static final int MIN_PLAYERS = 2;
    public static final int MAX_PLAYERS = 50;

    // ---------------- Module 1: Turf Booking ----------------

    /** Every new turf gets 24 one-hour slots: "00:00 - 00:50" ... "23:00 - 23:50". */
    public List<String> generateSlots() {
        List<String> slots = new ArrayList<>();
        for (int hour = 0; hour < SLOTS_PER_TURF; hour++) {
            String h = String.format("%02d", hour);
            slots.add(h + ":00 - " + h + ":50");
        }
        return slots;
    }

    /** Turf price per hour must be more than 0. */
    public boolean isValidPrice(double price) {
        return price > 0;
    }

    /** A slot can be booked only if it is not blocked, not already booked,
     *  and belongs to the turf that the player is booking. */
    public boolean canBookSlot(boolean blocked, boolean booked, int slotTurfId, int bookingTurfId) {
        if (blocked || booked) {
            return false;
        }
        return slotTurfId == bookingTurfId;
    }

    /** The owner can block a slot only if nobody has booked it. */
    public boolean canBlockSlot(boolean booked) {
        return !booked;
    }

    /** Total amount = price per hour x number of slots. At least one slot is needed. */
    public double calculateTotal(double pricePerHour, int numberOfSlots) {
        if (numberOfSlots < 1) {
            throw new IllegalArgumentException("You must select at least one slot to book!");
        }
        return pricePerHour * numberOfSlots;
    }

    /** A player can cancel a booking only while it is still Pending. */
    public boolean canCancelBooking(String status) {
        return "Pending".equals(status);
    }

    // ---------------- Module 2: Community ----------------

    /** Community name is required (not empty). */
    public boolean isValidCommunityName(String name) {
        return name != null && !name.trim().isEmpty();
    }

    /** Maximum players must be between 2 and 50. */
    public boolean isValidMaxPlayers(int maxPlayers) {
        return maxPlayers >= MIN_PLAYERS && maxPlayers <= MAX_PLAYERS;
    }

    /** A community name must not already exist (not case-sensitive). */
    public boolean isDuplicateName(String name, List<String> existingNames) {
        for (String existing : existingNames) {
            if (existing.equalsIgnoreCase(name.trim())) {
                return true;
            }
        }
        return false;
    }

    /** A player can join only if not already a member and the community is not full. */
    public boolean canJoin(int currentMembers, int maxPlayers, boolean alreadyMember) {
        if (alreadyMember) {
            return false;
        }
        return currentMembers < maxPlayers;
    }

    /** A member can leave, but the creator cannot leave their own community. */
    public boolean canLeave(boolean isMember, boolean isCreator) {
        return isMember && !isCreator;
    }

    /** A chat message cannot be empty or only spaces. */
    public boolean isValidMessage(String text) {
        return text != null && !text.trim().isEmpty();
    }
}
