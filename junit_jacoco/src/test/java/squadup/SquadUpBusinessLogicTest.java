package squadup;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertThrows;
import static org.junit.jupiter.api.Assertions.assertTrue;

import java.util.Arrays;
import java.util.List;

import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.DisplayName;
import org.junit.jupiter.api.Test;

/**
 * JUnit 5 tests for SquadUpBusinessLogic.
 * Related manual / automated test case IDs are given in each display name.
 */
public class SquadUpBusinessLogicTest {

    private SquadUpBusinessLogic logic;

    @BeforeEach
    void setUp() {
        logic = new SquadUpBusinessLogic();
    }

    // ---------------- Module 1: Turf Booking ----------------

    @Test
    @DisplayName("JU-01 New turf gets 24 slots from 00:00 to 23:50 (TB-10)")
    void newTurfGets24Slots() {
        List<String> slots = logic.generateSlots();
        assertEquals(24, slots.size());
        assertEquals("00:00 - 00:50", slots.get(0));
        assertEquals("23:00 - 23:50", slots.get(23));
    }

    @Test
    @DisplayName("JU-02 Positive turf price is accepted (TB-10)")
    void positivePriceIsValid() {
        assertTrue(logic.isValidPrice(800));
    }

    @Test
    @DisplayName("JU-03 Zero or negative turf price is rejected (TB-11, BUG-04)")
    void zeroOrNegativePriceIsInvalid() {
        assertFalse(logic.isValidPrice(0));
        assertFalse(logic.isValidPrice(-1000));
    }

    @Test
    @DisplayName("JU-04 Available slot of the same turf can be booked (TB-02)")
    void availableSlotCanBeBooked() {
        assertTrue(logic.canBookSlot(false, false, 1, 1));
    }

    @Test
    @DisplayName("JU-05 Blocked slot cannot be booked (TB-08, BUG-01)")
    void blockedSlotCannotBeBooked() {
        assertFalse(logic.canBookSlot(true, false, 1, 1));
    }

    @Test
    @DisplayName("JU-06 Already booked slot cannot be booked again")
    void bookedSlotCannotBeBookedAgain() {
        assertFalse(logic.canBookSlot(false, true, 1, 1));
    }

    @Test
    @DisplayName("JU-07 Slot of another turf cannot be booked (BUG-02)")
    void slotOfAnotherTurfCannotBeBooked() {
        assertFalse(logic.canBookSlot(false, false, 2, 1));
    }

    @Test
    @DisplayName("JU-08 Owner can block a free slot but not a booked slot (TB-08, TB-09, BUG-03)")
    void ownerCanBlockOnlyFreeSlot() {
        assertTrue(logic.canBlockSlot(false));
        assertFalse(logic.canBlockSlot(true));
    }

    @Test
    @DisplayName("JU-09 Total amount = price x number of slots (TB-03)")
    void totalAmountIsCalculated() {
        assertEquals(1400.0, logic.calculateTotal(700, 2), 0.001);
    }

    @Test
    @DisplayName("JU-10 Booking with zero slots throws an error (TB-04)")
    void bookingWithZeroSlotsThrowsError() {
        IllegalArgumentException error = assertThrows(IllegalArgumentException.class,
                () -> logic.calculateTotal(700, 0));
        assertEquals("You must select at least one slot to book!", error.getMessage());
    }

    @Test
    @DisplayName("JU-11 Only a Pending booking can be cancelled (TB-07)")
    void onlyPendingBookingCanBeCancelled() {
        assertTrue(logic.canCancelBooking("Pending"));
        assertFalse(logic.canCancelBooking("Approved"));
        assertFalse(logic.canCancelBooking("Rejected"));
    }

    // ---------------- Module 2: Community ----------------

    @Test
    @DisplayName("JU-12 Community name is required (CM-01, CM-02)")
    void communityNameIsRequired() {
        assertTrue(logic.isValidCommunityName("MITAOE Strikers"));
        assertFalse(logic.isValidCommunityName(""));
        assertFalse(logic.isValidCommunityName("   "));
        assertFalse(logic.isValidCommunityName(null));
    }

    @Test
    @DisplayName("JU-13 Max players must be between 2 and 50 (CM-03)")
    void maxPlayersMustBeBetween2And50() {
        assertTrue(logic.isValidMaxPlayers(2));
        assertTrue(logic.isValidMaxPlayers(50));
        assertFalse(logic.isValidMaxPlayers(1));
        assertFalse(logic.isValidMaxPlayers(51));
    }

    @Test
    @DisplayName("JU-14 Duplicate community name is detected, ignoring case (CM-04)")
    void duplicateNameIsDetected() {
        List<String> existing = Arrays.asList("Champions FC", "Team Avengers");
        assertTrue(logic.isDuplicateName("champions fc", existing));
        assertFalse(logic.isDuplicateName("MITAOE Strikers", existing));
    }

    @Test
    @DisplayName("JU-15 Player can join a community that has free places (CM-06)")
    void playerCanJoinCommunityWithFreePlaces() {
        assertTrue(logic.canJoin(1, 11, false));
    }

    @Test
    @DisplayName("JU-16 Cannot join a full community or join twice (CM-07)")
    void cannotJoinFullCommunityOrJoinTwice() {
        assertFalse(logic.canJoin(2, 2, false));
        assertFalse(logic.canJoin(2, 11, true));
    }

    @Test
    @DisplayName("JU-17 Member can leave, creator cannot leave (CM-11, CM-12)")
    void memberCanLeaveButCreatorCannot() {
        assertTrue(logic.canLeave(true, false));
        assertFalse(logic.canLeave(true, true));
        assertFalse(logic.canLeave(false, false));
    }

    @Test
    @DisplayName("JU-18 Empty chat message is rejected (CM-08, CM-09)")
    void emptyMessageIsRejected() {
        assertTrue(logic.isValidMessage("Ready for Sunday match!"));
        assertFalse(logic.isValidMessage("   "));
        assertFalse(logic.isValidMessage(null));
    }
}
