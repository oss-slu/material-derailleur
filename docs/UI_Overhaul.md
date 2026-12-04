# Material Derailleur UI Overhaul

**Tech Lead:** Matthew Shereni

**Developers:** Clarisa Aguayo & Tori Willis

> **During the Capstone Course (Fall 2026 Sprint 6, to be exact), we made some UI changes to the application. Although we made a few changes to certain pages, we hope that the next team of developers can complete the task of revamping the rest of the application to match the new UI.**

## Change #1: The “Welcome Page”

**Before**

![](images/welcome-before.png)

**After**

![](images/welcome-after.png)

When you run the app, before you register or sign up, we wanted our presentation to look better than before. We chose a warmer, darker color scheme instead of the bright, loud one. We added two buttons so that the user can have an easier and more noticeable way to access those pages. Lastly, we fixed the navbar so that it has a logo that fits with the dark blue and added borders underneath the text to show what page the user is currently on.

---

## Change #2: Login/ Register Page

**Before**

![](images/login-before.jpg)

![](images/register-before.png)

**After**

![](images/login-after.jpg)

![](images/register-after.jpg)

The login and register pages are potentially the most used pages in our app (especially the sign-up page). Both pages are similar, with minor differences, so we tried to emphasize the new changes. Each page has its own message, so you can tell what page you’re on.

---

## Change #3: “Welcome Page” (Signed in)

Similar to the welcome page before you log in. The only difference is that there are more options to other pages, and you can see your “role” and the logout button at the top right.

![](images/welcome-signed-in.png)

---

## Change #4: Image Approval page

**Before**

**\*This page isn’t the accurate version. We were in the initial stages of changing it, but this screenshot is the closest one we have of the original page**

![](images/image-approval-before.jpg)

**After**

![](images/image-approval-after.png)

Our original image approval page felt a bit outdated. Although everything was working functionally, we felt that it was better to revise the page to make it look less like a long Excel sheet. We dropped the table component that we were using and grouped each category into cards. These cards have the same categories, but everything is now easier to look at. We also did some realignment with our header by centering it and placing a border underneath. Also, we moved the “send approved emails” button to the far right.

---

## Change #5: User Management Page

**Before**

The original user management page was similar to the image approval page. Both were displayed in a table-like format.

**After**

![](images/user-management-after.png)

Now, we have a page that organizes each user into their own cards, making the information easier to read. Each card has important user information like the user's name, email, role, and account status.

---

## Design Specifications

### Typography

The redesigned Login and Register pages use two main fonts:

- **Inter:** Used for general text, form labels, descriptions, and buttons.

  Supports font weights from 400 to 600

- **Saira Condensed:** Used for the large page headings. Uses font weight of 900 (Black).

**Font Sizes:**

- **Main headings:** 40-60px, depending on screen size
- **Descriptions:** 16px
- **Form labels and general form text:** 14px
- **Input labels:** 15px
- **Primary buttons:** 16px
- **Small heading labels:** 12px, uppercase with increased letter spacing

Both fonts are stored locally in `.woff2` format, and their license files are included in the project

### Color Scheme

- **Main text:** Dark navy blue (`#18354B`)
- **Secondary text:** Muted blue gray (`#637685`)
- **Main page background:** Very light blue (`#F6FAFB`)
- **Primary buttons:** Teal blue (`#299CC5`)
- **Button hover:** Lighter teak (`#42ACD1`)
- **Links and accents:** Dark teal blue (`#247494`)
- **Input borders:** Light blue gray (`#CCD9DF`)
- **Input backgrounds:** White (`#FFFFFF`)
- **Error messages:** Dark red (`#A32222`)

### Images

The Login and Register pages use images representing BWorks and its community activities.

The redesign includes three image assets:

- `Bike-workshop.png`
- `Learning-together.png`
- `Be-more.png`

**Image specifications:**

- **Rounded corners:** 16px
- Images scale while maintaining their original proportions

Future developers should obtain images through the BWorks website or find images that are representative of BWorks.

### Layout and Spacing

The Login and Register pages share the `AuthPageLayout` component to maintain consistency.

- **Desktop layout:** Two columns, the form on the left and images on the right
- **Mobile Layout:** Changes to a single column at screen widths of 760px or less
- **Maximum layout width:** 1440px
- **Maximum content width:** 480px
- **Maximum form width:** 440px
- **Form field spacing:** 22px by default, adjusted for shorter desktop screens
- **Input fields:** 56px height by default, with 8px rounded corners
- **Primary buttons:** 56px minimum height by default, with 8px rounded corners

### Guidelines for Future Developers

- Continue using the existing fonts and color scheme when redesigning additional pages.
- Reuse established components frequently to maintain consistency.
- Maintain consistent spacing, button sizes, and border styles.
- Keep navigation and main actions easy to find.
- Test redesigned pages on desktop and mobile screens.
- Preserve existing functionality when making UI changes.
